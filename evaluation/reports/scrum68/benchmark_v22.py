"""SCRUM-68 reproducible retrieval & GPT token benchmark on snapshot v2.2."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

# Ensure backend test auth env vars exist before importing app
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("APP_ENV", "dev")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:3000")
os.environ.setdefault(
    "AUTH_TOKENS",
    "test-token-alice-local:alice:thtax:researcher+reviewer",
)

import httpx
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine, func, select
from sqlalchemy.orm import Session

from ai_engine.guardrails import prepare_research, redact_text
from ai_engine.guardrails.llm_assessor import PROMPT as ASSESSOR_PROMPT
from ai_engine.retrieval.bm25 import recommend_limit
from ai_engine.synthesis.prompt_templates import build_messages
from app.core.database import Base, get_db
from app.main import app
from app.models import LegalApplicability, LegalChunk, LegalDocument
from app.services import source_service
from app.services.guarded_research_service import _bounds, _status, _text
from app.services.legal_ingestion_service import ingest_legal_document
from app.services.legal_metadata import clause_label, effective_from
from scripts.import_legal_document import snapshot_payloads

SNAPSHOT_PATH = ROOT / "data_pipeline/local_data/snapshots/snapshot_v2.2.json"
SCRUM50_DIR = ROOT / "evaluation/reports/scrum50"
OUTPUT_DIR = ROOT / "evaluation/reports/scrum68"

TAX_MAP = {"TNCN": "PIT", "TNDN": "CIT", "GTGT": "VAT", "PIT": "PIT", "CIT": "CIT", "VAT": "VAT"}
AUTH_HEADERS = {"Authorization": "Bearer test-token-alice-local"}
TOKEN_URL = "https://api.openai.com/v1/responses/input_tokens"
CHAT_URL = "https://api.openai.com/v1/chat/completions"


def percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(pct * len(ordered)) - 1)]


def chunk_stable_id(chunk: LegalChunk) -> str:
    clause = clause_label(chunk.clause_number) or "0"
    point = (chunk.point_letter or "").strip() or "0"
    return f"{chunk.document.doc_code}::D{chunk.article_number}::K{clause}::P{point}"


def hit_stable_id(hit: dict) -> str:
    clause = str(hit.get("khoan") or "0").strip()
    point = str(hit.get("diem") or "0").strip()
    return f"{hit['legal_identifier']}::D{hit.get('dieu') or ''}::K{clause}::P{point}"


def sha256_lf(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def load_scrum50_cases() -> tuple[list[dict], dict[str, list[dict]]]:
    cases = list(csv.DictReader((SCRUM50_DIR / "case_results.csv").open(encoding="utf-8-sig", newline="")))
    groups: dict[str, list[dict]] = defaultdict(list)
    with (SCRUM50_DIR / "evidence_diagnostics.csv").open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            ids = [value for value in row["acceptable_stable_ids"].split(";") if value]
            groups[row["case_id"]].append({"evidence_id": row["evidence_id"], "stable_ids": ids})
    return cases, groups


def load_scrum60_questions() -> list[dict]:
    local_path = ROOT / "evaluation/datasets/scrum60_acceptance_questions.json"
    if local_path.is_file():
        return json.loads(local_path.read_text(encoding="utf-8"))["questions"]
    raw = subprocess.check_output(
        ["git", "show", "origin/feature/scrum-60-system-testing:evaluation/datasets/scrum60_acceptance_questions.json"],
        cwd=str(ROOT),
    ).decode("utf-8")
    return json.loads(raw)["questions"]


def norm_tax(value: str | None) -> str | None:
    key = (value or "").strip()
    return TAX_MAP.get(key, key) or None


def build_v22_sqlite(db_path: Path) -> tuple[object, dict]:
    engine = create_engine(URL.create("sqlite", database=str(db_path)))
    Base.metadata.create_all(bind=engine)
    snapshot = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    source_service._RETRIEVER_CACHE.clear()
    with Session(engine) as db:
        for payload in snapshot_payloads(snapshot, "2026-12-25"):
            ingest_legal_document(db, payload)
        db.commit()
        doc_count = db.scalar(select(func.count(LegalDocument.id)))
        chunk_count = db.scalar(select(func.count(LegalChunk.id)))
        app_count = db.scalar(select(func.count(LegalApplicability.id)))
        docs = [
            {
                "doc_code": doc.doc_code,
                "doc_type": doc.doc_type,
                "hierarchy_level": doc.hierarchy_level,
                "effective_date": doc.effective_date.date().isoformat() if doc.effective_date else None,
                "expiry_date": doc.expiry_date.date().isoformat() if doc.expiry_date else None,
                "chunk_count": db.scalar(select(func.count(LegalChunk.id)).where(LegalChunk.doc_id == doc.id)),
            }
            for doc in db.scalars(select(LegalDocument).order_by(LegalDocument.id)).all()
        ]
    summary = {
        "snapshot_file": str(SNAPSHOT_PATH.relative_to(ROOT)).replace("\\", "/"),
        "snapshot_sha256_lf": sha256_lf(SNAPSHOT_PATH),
        "documents": doc_count,
        "chunks": chunk_count,
        "applicability_rules": app_count,
        "document_breakdown": docs,
    }
    return engine, summary


def retrieve_via_api(client: TestClient, case: dict, limit: int | None) -> tuple[list[dict], float]:
    params: dict[str, object] = {"q": case["search_query"]}
    if limit is not None:
        params["limit"] = limit
    else:
        params["adaptive"] = "true"
    if case.get("tax_period"):
        params["tax_period"] = case["tax_period"]
    if case.get("as_of"):
        params["as_of"] = case["as_of"]
    tt = norm_tax(case.get("tax_filter_applied"))
    if tt:
        params["tax_type"] = tt
    started = time.perf_counter_ns()
    response = client.get("/api/v1/sources/search", params=params, headers=AUTH_HEADERS)
    elapsed_ms = (time.perf_counter_ns() - started) / 1_000_000
    response.raise_for_status()
    return response.json(), elapsed_ms


def build_backend_stage_payloads(db: Session, hits: list[dict], case: dict) -> dict:
    ids = [int(hit["source_id"]) for hit in hits]
    chunks_by_id = {
        chunk.id: chunk
        for chunk in db.scalars(select(LegalChunk).where(LegalChunk.id.in_(ids))).all()
    } if ids else {}
    rows = [(chunks_by_id[cid], 0.0) for cid in ids if cid in chunks_by_id]
    question = case["question"]
    tax_period = case.get("tax_period") or None
    as_of = date.fromisoformat(case["as_of"]) if case.get("as_of") else None
    facts = case.get("query_context") or None
    start, end = _bounds(tax_period, as_of)
    combined_text = _text(question, facts)
    starts = {chunk.id: effective_from(chunk, combined_text, tax_period) for chunk, _ in rows}
    passages = [
        {
            "passage_id": str(chunk.id),
            "legal_identifier": chunk.document.doc_code,
            "text": chunk.content,
            "dieu": getattr(chunk, "article_number", None),
            "khoan": clause_label(getattr(chunk, "clause_number", None)),
            "diem": getattr(chunk, "point_letter", None) or None,
            "doc_type": getattr(chunk.document, "doc_type", None),
            "effective_date": starts[chunk.id].isoformat() if getattr(chunk, "effective_date", None) else None,
            "expiry_date": (
                e.isoformat()
                if (e := getattr(chunk, "expiry_date", None) or getattr(chunk.document, "expiry_date", None))
                else None
            ),
            "version": getattr(chunk, "version", None),
            "status": _status(chunk, start, end, starts[chunk.id]),
            "document_effective_date": (
                chunk.document.effective_date.isoformat() if getattr(chunk.document, "effective_date", None) else None
            ),
            "document_version": getattr(chunk.document, "version", None),
            "source_page": getattr(chunk, "source_page", None),
        }
        for chunk, _ in rows
    ]
    safe = prepare_research(question, passages)
    redacted_facts = redact_text(facts).text if facts else None
    assessor_payload = {
        "question": safe.query,
        "tax_period": tax_period,
        "facts": redacted_facts,
        "passages": list(safe.passages),
    }
    assessor_messages = [
        {"role": "system", "content": ASSESSOR_PROMPT},
        {"role": "user", "content": json.dumps(assessor_payload, ensure_ascii=False)},
    ]
    synthesis_messages = build_messages(
        safe.query,
        list(safe.passages),
        facts=redacted_facts or "",
        tax_period=tax_period,
    )
    return {
        "passage_count": len(safe.passages),
        "assessor_messages": assessor_messages,
        "synthesis_messages": synthesis_messages,
        "assessor_chars": sum(len(m["content"]) for m in assessor_messages),
        "synthesis_chars": sum(len(m["content"]) for m in synthesis_messages),
    }


def count_openai_input_tokens(http_client: httpx.Client, api_key: str, model: str, messages: list[dict]) -> int:
    payload = {
        "model": model,
        "instructions": messages[0]["content"],
        "input": messages[1]["content"],
    }
    response = http_client.post(
        TOKEN_URL,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=payload,
    )
    response.raise_for_status()
    return int(response.json()["input_tokens"])


def run_live_gpt_chat(http_client: httpx.Client, api_key: str, model: str, messages: list[dict]) -> dict:
    payload = {
        "model": model,
        "messages": messages,
        "response_format": {"type": "json_object"},
        "max_completion_tokens": 2048,
    }
    started = time.perf_counter_ns()
    response = http_client.post(
        CHAT_URL,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=payload,
    )
    elapsed_ms = round((time.perf_counter_ns() - started) / 1_000_000, 1)
    response.raise_for_status()
    body = response.json()
    usage = body.get("usage") or {}
    content = body["choices"][0]["message"]["content"]
    parsed = json.loads(content)
    return {
        "latency_ms": elapsed_ms,
        "finish_reason": body["choices"][0].get("finish_reason"),
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "total_tokens": usage.get("total_tokens"),
        "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
        "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
        "parsed": parsed,
    }


def evaluate_29_cases(
    client: TestClient,
    engine,
    cases: list[dict],
    groups: dict[str, list[dict]],
    repeats: int,
    count_tokens: bool,
    api_key: str | None,
    model: str,
) -> dict:
    all_stable_ids: set[str] = set()
    with Session(engine) as db:
        for chunk in source_service.load_search_candidates(db):
            all_stable_ids.add(chunk_stable_id(chunk))

    modes = [("top5", 5), ("top10", 10), ("adaptive", None)]
    results: dict[str, dict] = {}
    http_client = httpx.Client(timeout=60.0) if count_tokens and api_key else None
    try:
        for mode_name, limit in modes:
            # Cold warm-up pass across all cases so cache and SQLite pages are warm
            for case in cases:
                retrieve_via_api(client, case, limit)

            case_rows = []
            all_latencies: list[float] = []
            matched_total = 0
            required_total = 0
            macro_recalls: list[float] = []
            failure_counts: Counter = Counter()
            selected_limit_counts: Counter = Counter()
            token_totals = {"assessor_input": 0, "synthesis_input": 0, "combined_input": 0}
            char_totals = {"assessor_chars": 0, "synthesis_chars": 0}

            with Session(engine) as db:
                for case in cases:
                    latencies = []
                    hits: list[dict] = []
                    for _ in range(repeats):
                        hits, ms = retrieve_via_api(client, case, limit)
                        latencies.append(ms)
                        all_latencies.append(ms)
                    retrieved_ids = [hit_stable_id(hit) for hit in hits]
                    effective_limit = limit if limit is not None else recommend_limit(case["search_query"])
                    selected_limit_counts[effective_limit] += 1

                    # Candidate set for failure classification
                    tt = norm_tax(case.get("tax_filter_applied"))
                    tp = case.get("tax_period") or None
                    ao = date.fromisoformat(case["as_of"]) if case.get("as_of") else None
                    cand_chunks = source_service.load_search_candidates(
                        db, tax_type=tt, tax_period=tp, as_of=ao, text=case["search_query"]
                    )
                    cand_ids = {chunk_stable_id(chunk) for chunk in cand_chunks}

                    case_groups = groups.get(case["case_id"], [])
                    ev_details = []
                    matched_case = 0
                    for grp in case_groups:
                        acceptable = set(grp["stable_ids"])
                        rank = next((i for i, sid in enumerate(retrieved_ids, 1) if sid in acceptable), None)
                        if rank is not None:
                            status = "retrieved"
                            matched_case += 1
                        elif acceptable & cand_ids:
                            status = "ranking_error"
                        elif acceptable & all_stable_ids:
                            status = "filtered_out"
                        else:
                            status = "missing_source"
                        failure_counts[status] += 1
                        ev_details.append({
                            "evidence_id": grp["evidence_id"],
                            "status": status,
                            "best_rank": rank,
                        })

                    if case_groups:
                        matched_total += matched_case
                        required_total += len(case_groups)
                        macro_recalls.append(matched_case / len(case_groups))

                    token_info = None
                    if case_groups:
                        stage_payloads = build_backend_stage_payloads(db, hits, case)
                        char_totals["assessor_chars"] += stage_payloads["assessor_chars"]
                        char_totals["synthesis_chars"] += stage_payloads["synthesis_chars"]
                        if http_client is not None and api_key:
                            a_tok = count_openai_input_tokens(
                                http_client, api_key, model, stage_payloads["assessor_messages"]
                            )
                            s_tok = count_openai_input_tokens(
                                http_client, api_key, model, stage_payloads["synthesis_messages"]
                            )
                            token_info = {
                                "passage_count": stage_payloads["passage_count"],
                                "assessor_input_tokens": a_tok,
                                "synthesis_input_tokens": s_tok,
                                "combined_input_tokens": a_tok + s_tok,
                            }
                            token_totals["assessor_input"] += a_tok
                            token_totals["synthesis_input"] += s_tok
                            token_totals["combined_input"] += a_tok + s_tok

                    case_rows.append({
                        "case_id": case["case_id"],
                        "case_type": case["case_type"],
                        "category": case["category"],
                        "tax_period": case.get("tax_period") or None,
                        "as_of": case.get("as_of") or None,
                        "effective_limit": effective_limit,
                        "candidate_count": len(cand_ids),
                        "returned_count": len(hits),
                        "matched_evidence": matched_case,
                        "required_evidence": len(case_groups),
                        "median_ms": round(statistics.median(latencies), 2),
                        "p95_ms": round(percentile(latencies, 0.95) or 0.0, 2),
                        "top_ids": retrieved_ids,
                        "evidence": ev_details,
                        "tokens": token_info,
                    })

            results[mode_name] = {
                "matched_evidence": matched_total,
                "required_evidence": required_total,
                "micro_recall": round(matched_total / required_total, 4) if required_total else None,
                "macro_recall": round(statistics.mean(macro_recalls), 4) if macro_recalls else None,
                "failure_counts": dict(failure_counts),
                "selected_limit_counts": dict(selected_limit_counts),
                "latency_samples": len(all_latencies),
                "median_ms": round(statistics.median(all_latencies), 2),
                "p95_ms": round(percentile(all_latencies, 0.95) or 0.0, 2),
                "char_totals": char_totals,
                "token_totals": token_totals if (count_tokens and api_key) else None,
                "cases": case_rows,
            }
    finally:
        if http_client is not None:
            http_client.close()
    return results


def run_filter_and_temporal_audit(client: TestClient) -> list[dict]:
    matter_id = client.post(
        "/api/v1/matters",
        json={"title": "SCRUM-68 Temporal Audit", "client_name": "Audit Client"},
        headers=AUTH_HEADERS,
    ).json()["id"]

    checks = []

    def check_search(name: str, params: dict, assert_fn):
        resp = client.get("/api/v1/sources/search", params=params, headers=AUTH_HEADERS)
        resp.raise_for_status()
        hits = resp.json()
        sids = [hit_stable_id(h) for h in hits]
        docs = sorted({h["legal_identifier"] for h in hits})
        passed, note = assert_fn(hits, sids, docs)
        checks.append({
            "check": name,
            "endpoint": "GET /api/v1/sources/search",
            "params": params,
            "passed": passed,
            "returned_count": len(hits),
            "top3": sids[:3],
            "docs": docs,
            "note": note,
        })

    # 1. Exact article/clause/point + new v2.2 instruments
    check_search(
        "vat_exact_point_d9_k1_pa",
        {"q": "điểm a khoản 1 Điều 9 Luật 48/2024/QH15", "tax_type": "VAT", "tax_period": "2026", "adaptive": "true"},
        lambda h, s, d: (len(h) == 5 and s[0] == "48/2024/QH15::D9::K1::Pa", f"limit={len(h)}, top1={s[:1]}"),
    )
    check_search(
        "vat_nd181_d26_non_cash_2025_08",
        {"q": "Điều 26 Nghị định 181/2025/NĐ-CP chứng từ thanh toán không dùng tiền mặt", "tax_type": "VAT", "tax_period": "2025-08", "adaptive": "true"},
        lambda h, s, d: (bool(s) and s[0].startswith("181/2025/NĐ-CP::D26"), f"top1={s[:1]}"),
    )
    check_search(
        "vat_tt69_2025_presence",
        {"q": "Thông tư 69/2025/TT-BTC hướng dẫn Luật Thuế giá trị gia tăng", "tax_type": "VAT", "tax_period": "2025-08"},
        lambda h, s, d: (bool(s) and s[0].startswith("69/2025/TT-BTC::"), f"top1={s[:1]}"),
    )
    # 2. Temporal expiry boundaries
    check_search(
        "vat_tt219_expired_in_2025_08",
        {"q": "Thông tư 219/2013/TT-BTC khấu trừ thuế GTGT", "tax_type": "VAT", "tax_period": "2025-08"},
        lambda h, s, d: ("219/2013/TT-BTC" not in d, f"docs={d}"),
    )
    check_search(
        "vat_tt219_active_in_2025_06",
        {"q": "Thông tư 219/2013/TT-BTC khấu trừ thuế GTGT", "tax_type": "VAT", "tax_period": "2025-06"},
        lambda h, s, d: ("219/2013/TT-BTC" in d and "48/2024/QH15" not in d, f"docs={d}"),
    )
    check_search(
        "cit_tt78_tt96_expired_after_2026_03_12",
        {"q": "Thông tư 78/2014/TT-BTC Thông tư 96/2015/TT-BTC chi phí được trừ", "tax_type": "CIT", "tax_period": "2026-04"},
        lambda h, s, d: ("78/2014/TT-BTC" not in d and "96/2015/TT-BTC" not in d, f"docs={d}"),
    )
    check_search(
        "cit_luat67_early_2025_09_tax_year_exception",
        {"q": "Điều 10 Luật 67/2025/QH15 thuế suất thuế TNDN", "tax_type": "CIT", "tax_period": "2025-09"},
        lambda h, s, d: ("67/2025/QH15" in d and s[0].startswith("67/2025/QH15::D10"), f"top1={s[:1]}"),
    )
    check_search(
        "cit_luat67_excluded_2024_12_and_as_of_2025_09",
        {"q": "Điều 10 Luật 67/2025/QH15 thuế suất thuế TNDN", "tax_type": "CIT", "as_of": "2025-09-15"},
        lambda h, s, d: ("67/2025/QH15" not in d, f"docs={d}"),
    )
    check_search(
        "cit_luat67_excluded_2024_12",
        {"q": "Điều 10 Luật 67/2025/QH15 thuế suất thuế TNDN", "tax_type": "CIT", "tax_period": "2024-12"},
        lambda h, s, d: ("67/2025/QH15" not in d, f"docs={d}"),
    )
    check_search(
        "cit_luat67_active_2025_10",
        {"q": "Điều 10 Luật 67/2025/QH15 thuế suất thuế TNDN", "tax_type": "CIT", "tax_period": "2025-10"},
        lambda h, s, d: ("67/2025/QH15" in d and s[0].startswith("67/2025/QH15::D10"), f"top1={s[:1]}"),
    )
    check_search(
        "pit_tt111_expired_on_2026_07_01",
        {"q": "Thông tư 111/2013/TT-BTC thu nhập chịu thuế TNCN", "tax_type": "PIT", "as_of": "2026-07-01"},
        lambda h, s, d: ("111/2013/TT-BTC" not in d and "109/2025/QH15" in d, f"docs={d}"),
    )
    # 3. Tax-year exception (SCRUM-63 + SCRUM-67) on 109/2025/QH15
    check_search(
        "pit_109_early_2026_03_resident_salary",
        {"q": "Thuế TNCN đối với tiền lương tiền công của cá nhân cư trú", "tax_type": "PIT", "tax_period": "2026-03"},
        lambda h, s, d: ("109/2025/QH15" in d, f"docs={d}"),
    )
    check_search(
        "pit_109_not_early_2026_03_transfer",
        {"q": "Thuế TNCN chuyển nhượng bất động sản của cá nhân cư trú", "tax_type": "PIT", "tax_period": "2026-03"},
        lambda h, s, d: ("109/2025/QH15" not in d, f"docs={d}"),
    )
    check_search(
        "pit_109_not_early_2025_12_salary",
        {"q": "Thuế TNCN đối với tiền lương tiền công của cá nhân cư trú", "tax_type": "PIT", "tax_period": "2025-12"},
        lambda h, s, d: ("109/2025/QH15" not in d, f"docs={d}"),
    )
    # 4. POST /api/v1/research end-to-end exception + material_facts check
    res_pos = client.post(
        "/api/v1/research",
        headers=AUTH_HEADERS,
        json={
            "matter_id": matter_id,
            "question": "Thuế TNCN đối với tiền lương, tiền công tháng 3/2026 tính thế nào?",
            "material_facts": "Cá nhân cư trú làm việc tại Việt Nam nhận tiền lương hàng tháng.",
            "tax_type": "PIT",
            "tax_period": "2026-03",
        },
    )
    res_pos.raise_for_status()
    pos_body = res_pos.json()
    pos_docs = sorted({s["legal_identifier"] for s in pos_body["sources"]})
    has_exc_warn = any("áp dụng từ kỳ tính thuế năm 2026" in w for w in pos_body["history"]["warnings"])
    checks.append({
        "check": "research_109_2026_03_resident_exception_warning",
        "endpoint": "POST /api/v1/research",
        "params": {"tax_type": "PIT", "tax_period": "2026-03", "resident": True},
        "passed": ("109/2025/QH15" in pos_docs and has_exc_warn),
        "returned_count": len(pos_body["sources"]),
        "top3": [hit_stable_id(s) for s in pos_body["sources"][:3]],
        "docs": pos_docs,
        "note": f"warnings={pos_body['history']['warnings']}",
    })

    res_neg = client.post(
        "/api/v1/research",
        headers=AUTH_HEADERS,
        json={
            "matter_id": matter_id,
            "question": "Thuế TNCN đối với tiền lương, tiền công tháng 3/2026 tính thế nào?",
            "material_facts": "Cá nhân không cư trú tại Việt Nam.",
            "tax_type": "PIT",
            "tax_period": "2026-03",
        },
    )
    res_neg.raise_for_status()
    neg_body = res_neg.json()
    neg_docs = sorted({s["legal_identifier"] for s in neg_body["sources"]})
    checks.append({
        "check": "research_109_2026_03_non_resident_excluded",
        "endpoint": "POST /api/v1/research",
        "params": {"tax_type": "PIT", "tax_period": "2026-03", "resident": False},
        "passed": ("109/2025/QH15" not in neg_docs),
        "returned_count": len(neg_body["sources"]),
        "top3": [hit_stable_id(s) for s in neg_body["sources"][:3]],
        "docs": neg_docs,
        "note": f"docs={neg_docs}",
    })

    return checks


def run_scrum60_audit(client: TestClient) -> dict:
    questions = load_scrum60_questions()
    rows = []
    exact_id_matched = 0
    exact_id_total = 0
    article_matched = 0
    article_total = 0
    for item in questions:
        q = item["question"]
        facts = item.get("material_facts") or ""
        rq = f"{q}\n{facts}".strip() if facts else q
        params: dict[str, object] = {"q": rq, "adaptive": "true"}
        if item.get("tax_period"):
            params["tax_period"] = item["tax_period"]
        tt = norm_tax(item.get("tax_type"))
        if tt:
            params["tax_type"] = tt
        resp = client.get("/api/v1/sources/search", params=params, headers=AUTH_HEADERS)
        resp.raise_for_status()
        hits = resp.json()
        sids = [hit_stable_id(h) for h in hits]
        expected = item.get("expected_sources") or []
        exp_status = []
        for exp in expected:
            if "::" in exp:
                exact_id_total += 1
                rank = next((i for i, s in enumerate(sids, 1) if s == exp), None)
                if rank is not None:
                    exact_id_matched += 1
                exp_status.append({"expected": exp, "type": "exact_id", "found": rank is not None, "rank": rank})
            elif " - Điều " in exp and exp.split(" - Điều ", 1)[1].strip()[:1].isdigit():
                article_total += 1
                doc_code, art_part = exp.split(" - Điều ", 1)
                prefix = f"{doc_code.strip()}::D{art_part.strip()}::"
                rank = next((i for i, s in enumerate(sids, 1) if s.startswith(prefix)), None)
                if rank is not None:
                    article_matched += 1
                exp_status.append({"expected": exp, "type": "article", "found": rank is not None, "rank": rank})
            else:
                article_total += 1
                doc_code = exp.split(" - ")[0].strip()
                rank = next((i for i, s in enumerate(sids, 1) if s.startswith(f"{doc_code}::")), None)
                if rank is not None:
                    article_matched += 1
                exp_status.append({"expected": exp, "type": "document", "found": rank is not None, "rank": rank})
        rows.append({
            "id": item["id"],
            "category": item.get("category"),
            "tax_type": tt,
            "tax_period": item.get("tax_period"),
            "adaptive_limit": recommend_limit(rq),
            "returned_count": len(hits),
            "top5": sids[:5],
            "all_ids": sids,
            "expected_check": exp_status,
        })
    return {
        "total_questions": len(questions),
        "exact_stable_id_recall": f"{exact_id_matched}/{exact_id_total}",
        "article_or_doc_recall": f"{article_matched}/{article_total}",
        "questions": rows,
    }


def run_live_gpt_sample(client: TestClient, engine, cases: list[dict], api_key: str, model: str) -> dict:
    sample_ids = ["SCRUM50-ACC-01", "SCRUM50-ACC-02", "SCRUM50-ACC-03"]
    by_id = {c["case_id"]: c for c in cases}
    runs = []
    with httpx.Client(timeout=90.0) as http_client, Session(engine) as db:
        for cid in sample_ids:
            case = by_id[cid]
            for mode_name, limit in [("top5", 5), ("top10", 10), ("adaptive", None)]:
                hits, _ = retrieve_via_api(client, case, limit)
                # Avoid duplicate live calls when adaptive chooses the exact same limit as top5 or top10
                eff_limit = limit if limit is not None else recommend_limit(case["search_query"])
                if mode_name == "adaptive":
                    prev = next(
                        r for r in runs
                        if r["case_id"] == cid and r["effective_limit"] == eff_limit
                    )
                    runs.append({**prev, "mode": "adaptive", "reused_from": prev["mode"]})
                    continue
                stage_payloads = build_backend_stage_payloads(db, hits, case)
                stage1 = run_live_gpt_chat(http_client, api_key, model, stage_payloads["assessor_messages"])
                stage2 = run_live_gpt_chat(http_client, api_key, model, stage_payloads["synthesis_messages"])
                parsed1 = stage1["parsed"]
                parsed2 = stage2["parsed"]
                sufficient_count = sum(
                    1 for a in (parsed1.get("assessments") or []) if a.get("sufficient") is True
                )
                cited_ids = sorted({
                    cid_ref
                    for sec_items in (parsed2.get("sections") or {}).values()
                    if isinstance(sec_items, list)
                    for item in sec_items
                    if isinstance(item, dict)
                    for cid_ref in (item.get("citation_ids") or [])
                })
                runs.append({
                    "case_id": cid,
                    "mode": mode_name,
                    "effective_limit": eff_limit,
                    "passage_count": stage_payloads["passage_count"],
                    "stage1_assessor": {
                        "prompt_tokens": stage1["prompt_tokens"],
                        "completion_tokens": stage1["completion_tokens"],
                        "total_tokens": stage1["total_tokens"],
                        "cached_tokens": stage1["cached_tokens"],
                        "reasoning_tokens": stage1["reasoning_tokens"],
                        "latency_ms": stage1["latency_ms"],
                        "context_complete": parsed1.get("context_complete"),
                        "query_supported": parsed1.get("query_supported"),
                        "conflicts_resolved": parsed1.get("conflicts_resolved"),
                        "sufficient_passages": sufficient_count,
                    },
                    "stage2_synthesis": {
                        "prompt_tokens": stage2["prompt_tokens"],
                        "completion_tokens": stage2["completion_tokens"],
                        "total_tokens": stage2["total_tokens"],
                        "cached_tokens": stage2["cached_tokens"],
                        "reasoning_tokens": stage2["reasoning_tokens"],
                        "latency_ms": stage2["latency_ms"],
                        "status": parsed2.get("status"),
                        "citation_count": len(cited_ids),
                        "clarification_count": len(parsed2.get("clarification_questions") or []),
                        "warnings_count": len(parsed2.get("warnings") or []),
                    },
                    "combined_prompt_tokens": (stage1["prompt_tokens"] or 0) + (stage2["prompt_tokens"] or 0),
                    "combined_completion_tokens": (stage1["completion_tokens"] or 0) + (stage2["completion_tokens"] or 0),
                    "combined_total_tokens": (stage1["total_tokens"] or 0) + (stage2["total_tokens"] or 0),
                })
    return {"model": model, "runs": runs}


def write_case_csv(bench: dict, path: Path) -> None:
    rows = []
    by_mode = {m: {c["case_id"]: c for c in bench[m]["cases"]} for m in ("top5", "top10", "adaptive")}
    for c10 in bench["top10"]["cases"]:
        cid = c10["case_id"]
        c5 = by_mode["top5"][cid]
        cad = by_mode["adaptive"][cid]
        rows.append({
            "case_id": cid,
            "case_type": c10["case_type"],
            "category": c10["category"],
            "tax_period": c10["tax_period"] or "",
            "as_of": c10["as_of"] or "",
            "candidate_count": c10["candidate_count"],
            "required_evidence": c10["required_evidence"],
            "top5_matched": c5["matched_evidence"],
            "top10_matched": c10["matched_evidence"],
            "adaptive_limit": cad["effective_limit"],
            "adaptive_matched": cad["matched_evidence"],
            "top5_tokens": (c5["tokens"] or {}).get("combined_input_tokens", ""),
            "top10_tokens": (c10["tokens"] or {}).get("combined_input_tokens", ""),
            "adaptive_tokens": (cad["tokens"] or {}).get("combined_input_tokens", ""),
            "top5_median_ms": c5["median_ms"],
            "top10_median_ms": c10["median_ms"],
            "adaptive_median_ms": cad["median_ms"],
        })
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--count-tokens", action="store_true")
    parser.add_argument("--live-gpt", action="store_true")
    args = parser.parse_args()

    env = {**dotenv_values(ROOT / ".env"), **os.environ}
    api_key = env.get("OPENAI_API_KEY") or None
    model = env.get("OPENAI_MODEL") or "gpt-5.4-mini"

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="scrum68_v22_") as tmp_dir:
        db_path = Path(tmp_dir) / "v22.sqlite3"
        engine, db_summary = build_v22_sqlite(db_path)

        def override_db():
            with Session(engine) as db:
                yield db

        app.dependency_overrides[get_db] = override_db
        try:
            with TestClient(app) as client:
                cases, groups = load_scrum50_cases()
                bench = evaluate_29_cases(
                    client, engine, cases, groups, args.repeats, args.count_tokens, api_key, model
                )
                temporal_audit = run_filter_and_temporal_audit(client)
                scrum60_audit = run_scrum60_audit(client)
                live_gpt = (
                    run_live_gpt_sample(client, engine, cases, api_key, model)
                    if args.live_gpt and api_key
                    else None
                )
        finally:
            app.dependency_overrides.pop(get_db, None)
            engine.dispose()

    git_rev = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=str(ROOT)).decode().strip()
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_revision": git_rev,
        "db_backend": "isolated_sqlite_from_snapshot_v2.2",
        "snapshot": db_summary,
        "benchmark_29": bench,
        "temporal_and_filter_audit": temporal_audit,
        "scrum60_qa_audit": scrum60_audit,
    }
    (OUTPUT_DIR / "results_v22.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    write_case_csv(bench, OUTPUT_DIR / "case_comparison.csv")
    if live_gpt is not None:
        (OUTPUT_DIR / "token_evaluation.json").write_text(
            json.dumps(
                {
                    "generated_at_utc": report["generated_at_utc"],
                    "model": model,
                    "input_token_summary_27_cases": {
                        mode: bench[mode]["token_totals"] for mode in ("top5", "top10", "adaptive")
                    },
                    "live_gpt_sample_3_cases": live_gpt,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    # Concise stdout summary
    print(f"Snapshot v2.2: {db_summary['documents']} docs, {db_summary['chunks']} chunks, {db_summary['applicability_rules']} applicability rules")
    for mode in ("top5", "top10", "adaptive"):
        m = bench[mode]
        tok = (m["token_totals"] or {}).get("combined_input")
        print(
            f"  {mode:8s}: recall={m['matched_evidence']}/{m['required_evidence']} "
            f"(micro={m['micro_recall']:.4f}, macro={m['macro_recall']:.4f}) "
            f"median={m['median_ms']}ms p95={m['p95_ms']}ms limits={m['selected_limit_counts']} tokens={tok}"
        )
    passed_checks = sum(1 for c in temporal_audit if c["passed"])
    print(f"Temporal & filter audit: {passed_checks}/{len(temporal_audit)} passed")
    for c in temporal_audit:
        if not c["passed"]:
            print("  FAILED CHECK:", c["check"], c["note"])
    print(
        f"SCRUM-60 QA audit: exact_id={scrum60_audit['exact_stable_id_recall']}, "
        f"article/doc={scrum60_audit['article_or_doc_recall']}"
    )
    if live_gpt is not None:
        print(f"Live GPT sample ({model}):")
        for r in live_gpt["runs"]:
            print(
                f"  {r['case_id']} [{r['mode']:8s}, lim={r['effective_limit']:2d}]: "
                f"prompt={r['combined_prompt_tokens']} comp={r['combined_completion_tokens']} "
                f"total={r['combined_total_tokens']} "
                f"s1_suff={r['stage1_assessor']['sufficient_passages']} "
                f"s2_status={r['stage2_synthesis']['status']} cites={r['stage2_synthesis']['citation_count']}"
            )


if __name__ == "__main__":
    main()
