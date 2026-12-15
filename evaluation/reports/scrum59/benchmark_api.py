"""Measure PostgreSQL-backed retrieval and Top-5/Top-10 prompt input sizes."""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import statistics
import time
from collections import Counter, defaultdict
from datetime import date, datetime, time as day_time
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import contains_eager

from ai_engine.guardrails import prepare_research, redact_text
from app.core.database import SessionLocal
from app.models.legal_source import LegalChunk, LegalDocument, LegalDocumentTaxScope
from app.services.legal_metadata import clause_label, period_bounds
from ai_engine.retrieval.bm25 import recommend_limit
from app.services.openai_research import (
    ASSESSMENT_INSTRUCTIONS,
    GENERATION_INSTRUCTIONS,
    _ASSESSMENT_SCHEMA,
    _RESEARCH_SCHEMA,
)


ROOT = (
    Path("/app/evaluation/reports/scrum50")
    if Path("/app/evaluation/reports/scrum50/case_results.csv").exists()
    else Path("/tmp/scrum59")
)
TOKEN_URL = "https://api.openai.com/v1/responses/input_tokens"
TOKEN_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")
TAX_MAP = {"TNCN": "PIT", "TNDN": "CIT", "PIT": "PIT", "CIT": "CIT", "VAT": "VAT"}
API_BASE = os.getenv("VNTAX_API_BASE_URL", "http://127.0.0.1:8000/api/v1").rstrip("/")


def percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(pct * len(ordered)) - 1)]


def stable_id(chunk: LegalChunk) -> str:
    document = chunk.document
    clause = clause_label(chunk.clause_number) or "0"
    point = (chunk.point_letter or "").strip() or "0"
    return f"{document.doc_code}::D{chunk.article_number}::K{clause}::P{point}"


def api_stable_id(hit: dict) -> str:
    clause = str(hit.get("khoan") or "0").strip()
    point = str(hit.get("diem") or "0").strip()
    return f"{hit['legal_identifier']}::D{hit.get('dieu') or ''}::K{clause}::P{point}"


def load_cases() -> tuple[list[dict], dict[str, list[dict]]]:
    cases = list(csv.DictReader((ROOT / "case_results.csv").open(encoding="utf-8-sig", newline="")))
    groups: dict[str, list[dict]] = defaultdict(list)
    with (ROOT / "evidence_diagnostics.csv").open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            ids = [value for value in row["acceptable_stable_ids"].split(";") if value]
            groups[row["case_id"]].append({"evidence_id": row["evidence_id"], "stable_ids": ids})
    return cases, groups


def tax_type(case: dict) -> str | None:
    value = (case.get("tax_filter_applied") or "").strip()
    return TAX_MAP.get(value, value) or None


def retrieve_api(client: httpx.Client, case: dict, limit: int | None) -> tuple[list[dict], float]:
    params = {"q": case["search_query"]}
    if limit is not None:
        params["limit"] = limit
    else:
        params["adaptive"] = "true"
    if case.get("tax_period"):
        params["tax_period"] = case["tax_period"]
    if case.get("as_of"):
        params["as_of"] = case["as_of"]
    if tax_type(case):
        params["tax_type"] = tax_type(case)
    started = time.perf_counter_ns()
    response = client.get(f"{API_BASE}/sources/search", params=params)
    elapsed_ms = (time.perf_counter_ns() - started) / 1_000_000
    response.raise_for_status()
    return response.json(), elapsed_ms


def candidate_stable_ids(db, case: dict) -> set[str]:
    stmt = (select(LegalChunk).join(LegalChunk.document)
            .options(contains_eager(LegalChunk.document)))
    kind = tax_type(case)
    if kind:
        stmt = stmt.where(LegalDocument.id.in_(select(LegalDocumentTaxScope.doc_id).where(
            LegalDocumentTaxScope.tax_type == kind)))
    bounds = period_bounds(case["tax_period"]) if case.get("tax_period") else None
    as_of = date.fromisoformat(case["as_of"]) if case.get("as_of") else None
    if bounds or as_of:
        start, end = bounds or (as_of, as_of)
        stmt = stmt.where(
            (LegalDocument.effective_date.is_(None)) |
            (LegalDocument.effective_date <= datetime.combine(end, day_time.max)),
            (LegalDocument.expiry_date.is_(None)) |
            (LegalDocument.expiry_date > datetime.combine(start, day_time.min)),
            (LegalChunk.effective_date.is_(None)) |
            (LegalChunk.effective_date <= datetime.combine(end, day_time.max)),
        )
    return {stable_id(chunk) for chunk in db.scalars(stmt.order_by(LegalChunk.id)).all()}


def build_passages(db, hits: list[dict], case: dict) -> dict:
    ids = [int(hit["source_id"]) for hit in hits]
    if not ids:
        passages = []
    else:
        stmt = (select(LegalChunk).join(LegalChunk.document)
                .options(contains_eager(LegalChunk.document)).where(LegalChunk.id.in_(ids)))
        chunks = {chunk.id: chunk for chunk in db.scalars(stmt).all()}
        passages = []
        for source_id in ids:
            chunk = chunks[source_id]
            doc = chunk.document
            passages.append({
                "passage_id": str(chunk.id),
                "legal_identifier": doc.doc_code,
                "text": chunk.content,
                "dieu": chunk.article_number,
                "khoan": clause_label(chunk.clause_number),
                "diem": (chunk.point_letter or "").strip() or None,
                "doc_type": getattr(chunk, "doc_type", None),
                "effective_date": chunk.effective_date.isoformat() if chunk.effective_date else None,
                "expiry_date": doc.expiry_date.isoformat() if doc.expiry_date else None,
                "version": doc.version,
                "source_page": chunk.source_page,
            })
    prepared = prepare_research(case["question"], passages)
    return {
        "question": prepared.query,
        "tax_period": redact_text(case.get("tax_period") or "").text,
        "material_facts": redact_text(case.get("query_context") or "").text,
        "passages": list(prepared.passages),
    }


def run_source_probes(client: httpx.Client) -> list[dict]:
    """Check the newly added Gazette texts through the same PostgreSQL API."""
    probes = [
        {
            "probe_id": "DECREE_181_ARTICLE_26_PAYMENT",
            "search_query": (
                "181/2025/NĐ-CP Điều 26 chứng từ thanh toán không dùng tiền mặt "
                "ngưỡng 5 triệu đồng, thuế GTGT tháng 8/2025"
            ),
            "expected_doc_code": "181/2025/NĐ-CP",
            "expected_article": "26",
        },
        {
            "probe_id": "CIRCULAR_69_VAT_SEARCHABLE",
            "search_query": (
                "69/2025/TT-BTC hồ sơ khai thuế giá trị gia tăng và chứng từ "
                "xuất khẩu hàng hóa dịch vụ"
            ),
            "expected_doc_code": "69/2025/TT-BTC",
            "expected_article": None,
        },
    ]
    results = []
    for probe in probes:
        case = {
            "search_query": probe["search_query"],
            "tax_period": "2025-08",
            "as_of": None,
            "tax_filter_applied": "VAT",
        }
        hits, elapsed_ms = retrieve_api(client, case, 10)
        stable_ids = [api_stable_id(hit) for hit in hits]
        matches = [
            rank for rank, hit in enumerate(hits, start=1)
            if hit.get("legal_identifier") == probe["expected_doc_code"]
            and (probe["expected_article"] is None
                 or str(hit.get("dieu") or "") == probe["expected_article"])
        ]
        results.append({
            **probe,
            "retrieval_latency_ms": elapsed_ms,
            "expected_found": bool(matches),
            "best_rank": min(matches) if matches else None,
            "top_stable_ids": stable_ids,
        })
    return results


def count_tokens(client: httpx.Client, api_key: str, instructions: str,
                 payload: dict, schema_name: str, schema: dict) -> int:
    request = {
        "model": TOKEN_MODEL,
        "instructions": instructions,
        "input": json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        "reasoning": {"effort": "low"},
        "text": {"format": {
            "type": "json_schema", "name": schema_name, "strict": True, "schema": schema,
        }},
    }
    response = client.post(TOKEN_URL, headers={"Authorization": f"Bearer {api_key}"}, json=request)
    if response.is_error:
        # Do not print provider bodies; they may contain request details.
        raise RuntimeError(f"OpenAI input-token count failed with HTTP {response.status_code}")
    return int(response.json()["input_tokens"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--count-tokens", action="store_true")
    parser.add_argument("--revision", default="unknown")
    parser.add_argument("--snapshot-version", default="v2.0-scrum49")
    parser.add_argument("--snapshot-chunks", type=int, default=1676)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")
    run_started_at = datetime.now().astimezone()

    cases, expected_groups = load_cases()
    auth_items = [item for item in os.environ.get("AUTH_TOKENS", "").split(",") if item.strip()]
    api_token = auth_items[0].split(":", 1)[0].strip() if auth_items else ""
    if not api_token:
        parser.error("AUTH_TOKENS is required inside the backend environment")
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if args.count_tokens and not openai_key:
        parser.error("OPENAI_API_KEY is required for exact input-token counting")

    api_client = httpx.Client(headers={"Authorization": f"Bearer {api_token}"}, timeout=45.0)
    token_client = httpx.Client(timeout=45.0) if args.count_tokens else None
    if args.count_tokens:
        token_client.headers.update({"Authorization": f"Bearer {openai_key}"})

    rows = []
    direct_source_probes = run_source_probes(api_client)
    latency: dict[int | str, list[float]] = {"adaptive": [], 5: [], 10: []}
    errors = []
    with SessionLocal() as db:
        corpus = list(db.scalars(select(LegalChunk).join(LegalChunk.document)
                                 .options(contains_eager(LegalChunk.document))).all())
        by_stable: dict[str, list[LegalChunk]] = defaultdict(list)
        for chunk in corpus:
            by_stable[stable_id(chunk)].append(chunk)
        document_count = int(db.scalar(select(func.count()).select_from(LegalDocument)) or 0)
        chunk_count = len(corpus)

        for case in cases:
            per_limit = {}
            candidates = candidate_stable_ids(db, case)
            for limit in ("adaptive", 5, 10):
                request_limit = None if limit == "adaptive" else limit
                # Warm the local API connection and index before timing samples.
                retrieve_api(api_client, case, request_limit)
                samples = []
                hits = []
                for _ in range(args.repeats):
                    hits, elapsed = retrieve_api(api_client, case, request_limit)
                    samples.append(elapsed)
                    latency[limit].append(elapsed)
                returned_ids = [api_stable_id(hit) for hit in hits]
                groups = expected_groups.get(case["case_id"], [])
                matched = []
                diagnostic = Counter()
                evidence_diagnostics = []
                for group in groups:
                    acceptable = set(group["stable_ids"])
                    matching_ranks = [
                        (rank, stable_id) for rank, stable_id in enumerate(returned_ids, start=1)
                        if stable_id in acceptable
                    ]
                    if matching_ranks:
                        matched.append(group["evidence_id"])
                        diagnostic["retrieved"] += 1
                        evidence_diagnostics.append({
                            "evidence_id": group["evidence_id"],
                            "acceptable_stable_ids": sorted(acceptable),
                            "best_rank": min(rank for rank, _ in matching_ranks),
                            "classification": "retrieved",
                        })
                        continue
                    present = acceptable.intersection(by_stable)
                    if not present:
                        diagnostic["missing_source"] += 1
                        classification = "missing_source"
                    elif not acceptable.intersection(candidates):
                        diagnostic["filtered_out"] += 1
                        classification = "filtered_out"
                    else:
                        diagnostic["ranking_error"] += 1
                        classification = "ranking_error"
                    evidence_diagnostics.append({
                        "evidence_id": group["evidence_id"],
                        "acceptable_stable_ids": sorted(acceptable),
                        "best_rank": None,
                        "classification": classification,
                    })

                required = len(groups)
                case_recall = len(matched) / required if required else None
                candidate_total = len(candidates)
                tokens_assessment = None
                tokens_generation = None
                if args.count_tokens and required:
                    payload = build_passages(db, hits, case)
                    tokens_assessment = count_tokens(
                        token_client, openai_key, ASSESSMENT_INSTRUCTIONS, payload,
                        "evidence_assessment", _ASSESSMENT_SCHEMA,
                    )
                    tokens_generation = count_tokens(
                        token_client, openai_key, GENERATION_INSTRUCTIONS, payload,
                        "tax_research_draft", _RESEARCH_SCHEMA,
                    )
                per_limit[limit] = {
                    "effective_limit": len(hits),
                    "adaptive_limit_recommended": recommend_limit(case["search_query"]),
                    "hits": len(hits),
                    "top_stable_ids": returned_ids,
                    "required_evidence_groups": required,
                    "matched_evidence_groups": len(matched),
                    "recall": case_recall,
                    "latency_ms_median": statistics.median(samples),
                    "latency_ms_p95": percentile(samples, 0.95),
                    "candidate_count": candidate_total,
                    "failure_counts": dict(diagnostic),
                    "evidence_diagnostics": evidence_diagnostics,
                    "assessment_input_tokens": tokens_assessment,
                    "generation_input_tokens": tokens_generation,
                    "two_stage_input_tokens_upper_bound": (
                        tokens_assessment + tokens_generation
                        if tokens_assessment is not None and tokens_generation is not None else None
                    ),
                }
            rows.append({"case_id": case["case_id"], "case_type": case["case_type"],
                         "question": case["question"], "tax_type": tax_type(case),
                         "tax_period": case.get("tax_period") or None, "limits": per_limit})

    summaries = {}
    for limit in ("adaptive", 5, 10):
        relevant = [row["limits"][limit] for row in rows if row["limits"][limit]["required_evidence_groups"]]
        required = sum(item["required_evidence_groups"] for item in relevant)
        matched = sum(item["matched_evidence_groups"] for item in relevant)
        summaries[str(limit)] = {
            "measured_requests": len(latency[limit]),
            "repeats_per_case": args.repeats,
            "api_latency_ms_median": statistics.median(latency[limit]) if latency[limit] else None,
            "api_latency_ms_p95": percentile(latency[limit], 0.95),
            "evidence_groups_required": required,
            "evidence_groups_retrieved": matched,
            "micro_recall": matched / required if required else None,
            "mean_case_recall": statistics.mean(item["recall"] for item in relevant) if relevant else None,
            "assessment_input_tokens": sum(item["limits"][limit]["assessment_input_tokens"] or 0 for item in rows),
            "generation_input_tokens": sum(item["limits"][limit]["generation_input_tokens"] or 0 for item in rows),
            "two_stage_input_tokens_upper_bound": sum(item["limits"][limit]["two_stage_input_tokens_upper_bound"] or 0 for item in rows),
            "failure_counts": dict(sum((Counter(item["limits"][limit]["failure_counts"]) for item in rows), Counter())),
        }
    tokens5 = summaries["5"]["two_stage_input_tokens_upper_bound"]
    tokens10 = summaries["10"]["two_stage_input_tokens_upper_bound"]
    summaries["token_savings_top5_vs_top10_pct"] = (
        round((1 - tokens5 / tokens10) * 100, 2) if tokens10 else None
    )
    adaptive_tokens = summaries["adaptive"]["two_stage_input_tokens_upper_bound"]
    summaries["token_savings_adaptive_vs_top10_pct"] = (
        round((1 - adaptive_tokens / tokens10) * 100, 2) if tokens10 else None
    )

    run_finished_at = datetime.now().astimezone()
    result = {
        "run_label": args.label,
        "started_at": run_started_at.isoformat(timespec="seconds"),
        "finished_at": run_finished_at.isoformat(timespec="seconds"),
        "started_at_bangkok": run_started_at.astimezone(
            ZoneInfo("Asia/Bangkok")
        ).isoformat(timespec="seconds"),
        "finished_at_bangkok": run_finished_at.astimezone(
            ZoneInfo("Asia/Bangkok")
        ).isoformat(timespec="seconds"),
        "revision": args.revision,
        "snapshot_version": args.snapshot_version,
        "snapshot_chunks_expected": args.snapshot_chunks,
        "postgres_documents": document_count,
        "postgres_chunks": chunk_count,
        "api_base": API_BASE,
        "token_model": TOKEN_MODEL if args.count_tokens else None,
        "token_count_note": (
            "Exact Responses input-token counts; generator context uses every Top-K hit, so the two-stage total is an upper bound."
            if args.count_tokens else None
        ),
        "direct_source_probes": direct_source_probes,
        "cases": rows,
        "summary": summaries,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    api_client.close()
    if token_client:
        token_client.close()
    print(json.dumps({
        "label": args.label,
        "postgres_documents": document_count,
        "postgres_chunks": chunk_count,
        "top5": summaries["5"],
        "top10": summaries["10"],
        "adaptive": summaries["adaptive"],
        "top5_token_savings_pct": summaries["token_savings_top5_vs_top10_pct"],
        "adaptive_token_savings_pct": summaries["token_savings_adaptive_vs_top10_pct"],
        "output": str(args.output),
    }, ensure_ascii=True))


if __name__ == "__main__":
    main()
