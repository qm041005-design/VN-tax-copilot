"""RFP M AI 01 / RES 02 Head-to-Head Benchmark: BM25 vs Semantic vs Hybrid RRF vs Hybrid + Cross-Encoder Rerank."""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import statistics
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("APP_ENV", "dev")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:3000")
os.environ.setdefault("AUTH_TOKENS", "test-token-alice-local:alice:thtax:researcher+reviewer")

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session

from ai_engine.reranker.cross_encoder import (
    DEFAULT_RERANKER_MODEL,
    FastEmbedCrossEncoderReranker,
    FeatureReranker,
)
from ai_engine.retrieval.semantic import DEFAULT_EMBEDDING_MODEL, DiskVectorCache, FastEmbedEncoder
from app.core.config import settings
from app.core.database import Base
from app.services import source_service
from app.services.legal_ingestion_service import ingest_legal_document
from app.services.legal_metadata import clause_label
from scripts.import_legal_document import snapshot_payloads

SNAPSHOT_PATH = ROOT / "data_pipeline/local_data/snapshots/snapshot_v2.2.json"
SCRUM50_DIR = ROOT / "evaluation/reports/scrum50"
PARAPHRASE_PATH = ROOT / "evaluation/datasets/vietnamese_paraphrase_retrieval/benchmark.json"
OUTPUT_DIR = ROOT / "evaluation/reports/ai01_hybrid_retrieval"

TAX_MAP = {"TNCN": "PIT", "TNDN": "CIT", "GTGT": "VAT", "PIT": "PIT", "CIT": "CIT", "VAT": "VAT"}
MODES = ("bm25", "semantic", "hybrid", "hybrid_feature_rerank", "hybrid_rerank")


def percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(pct * len(ordered)) - 1)]


def chunk_sid(chunk) -> str:
    clause = clause_label(chunk.clause_number) or "0"
    point = (chunk.point_letter or "").strip() or "0"
    return f"{chunk.document.doc_code}::D{chunk.article_number}::K{clause}::P{point}"


def norm_tax(value: str | None) -> str | None:
    key = (value or "").strip()
    return TAX_MAP.get(key, key) or None


def load_scrum50() -> tuple[list[dict], dict[str, list[dict]]]:
    cases = list(csv.DictReader((SCRUM50_DIR / "case_results.csv").open(encoding="utf-8-sig", newline="")))
    groups: dict[str, list[dict]] = defaultdict(list)
    with (SCRUM50_DIR / "evidence_diagnostics.csv").open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            ids = [v for v in row["acceptable_stable_ids"].split(";") if v]
            groups[row["case_id"]].append({"evidence_id": row["evidence_id"], "stable_ids": ids})
    return cases, groups


def load_scrum60() -> list[dict]:
    raw = subprocess.check_output(
        ["git", "show", "origin/feature/scrum-60-system-testing:evaluation/datasets/scrum60_acceptance_questions.json"],
        cwd=str(ROOT),
    ).decode("utf-8")
    return json.loads(raw)["questions"]


def eval_scrum50_suite(db: Session, cases: list[dict], groups: dict[str, list[dict]], mode: str, encoder, reranker) -> dict:
    from ai_engine.retrieval.bm25 import recommend_limit

    api_mode = "hybrid_rerank" if mode == "hybrid_feature_rerank" else mode
    # Single warm-up query so ONNX/vector caches are loaded before timing
    first_case = next(c for c in cases if c["case_id"] in groups)
    source_service.search(
        db, first_case["search_query"], limit=10,
        tax_type=norm_tax(first_case.get("tax_filter_applied")),
        tax_period=first_case.get("tax_period") or None,
        as_of=date.fromisoformat(first_case["as_of"]) if first_case.get("as_of") else None,
        mode=api_mode, encoder=encoder, reranker=reranker,
    )

    matched5 = matched10 = matched_ad = required = 0
    mrr_list: list[float] = []
    macro5: list[float] = []
    macro10: list[float] = []
    latencies: list[float] = []
    by_cat: dict[str, dict[str, int]] = defaultdict(lambda: {"m5": 0, "m10": 0, "req": 0})
    misses10 = []

    for c in cases:
        cid = c["case_id"]
        if cid not in groups:
            continue
        q = c["search_query"]
        tt = norm_tax(c.get("tax_filter_applied"))
        tp = c.get("tax_period") or None
        ao = date.fromisoformat(c["as_of"]) if c.get("as_of") else None

        t0 = time.perf_counter_ns()
        hits10 = [
            chunk_sid(ch)
            for ch, _ in source_service.search(
                db, q, limit=10, tax_type=tt, tax_period=tp, as_of=ao,
                mode=api_mode, encoder=encoder, reranker=reranker,
            )
        ]
        latencies.append((time.perf_counter_ns() - t0) / 1_000_000)
        # Measure exact Top-5 on bm25/hybrid (important when _provision_coverage_hits depends on limit)
        api_mode = "hybrid_rerank" if mode == "hybrid_feature_rerank" else mode
        hits5 = (
            [
                chunk_sid(ch)
                for ch, _ in source_service.search(
                    db, q, limit=5, tax_type=tt, tax_period=tp, as_of=ao,
                    mode=api_mode, encoder=encoder, reranker=reranker,
                )
            ]
            if mode != "hybrid_rerank"
            else hits10[:5]
        )
        eff_ad = recommend_limit(q)
        hits_ad = hits10 if eff_ad == 10 else hits5

        c_m5 = c_m10 = 0
        best_rr = 0.0
        for grp in groups[cid]:
            acc = set(grp["stable_ids"])
            required += 1
            by_cat[c["category"]]["req"] += 1
            r10 = next((i for i, s in enumerate(hits10, 1) if s in acc), None)
            if r10 is not None:
                matched10 += 1
                c_m10 += 1
                by_cat[c["category"]]["m10"] += 1
                best_rr = max(best_rr, 1.0 / r10)
            else:
                misses10.append({"case_id": cid, "evidence_id": grp["evidence_id"], "top3": hits10[:3]})
            if set(hits5) & acc:
                matched5 += 1
                c_m5 += 1
                by_cat[c["category"]]["m5"] += 1
            if set(hits_ad) & acc:
                matched_ad += 1
        mrr_list.append(best_rr)
        macro5.append(c_m5 / len(groups[cid]))
        macro10.append(c_m10 / len(groups[cid]))

    return {
        "micro_recall_at_5": round(matched5 / required, 4),
        "micro_recall_at_10": round(matched10 / required, 4),
        "micro_recall_adaptive": round(matched_ad / required, 4),
        "macro_recall_at_5": round(statistics.mean(macro5), 4),
        "macro_recall_at_10": round(statistics.mean(macro10), 4),
        "mrr_at_10": round(statistics.mean(mrr_list), 4),
        "matched_5": f"{matched5}/{required}",
        "matched_10": f"{matched10}/{required}",
        "matched_adaptive": f"{matched_ad}/{required}",
        "median_ms": round(statistics.median(latencies), 2),
        "p95_ms": round(percentile(latencies, 0.95) or 0.0, 2),
        "by_category": {
            cat: {
                "recall_at_5": round(v["m5"] / v["req"], 4),
                "recall_at_10": round(v["m10"] / v["req"], 4),
                "matched_10": f"{v['m10']}/{v['req']}",
            }
            for cat, v in sorted(by_cat.items())
        },
        "misses_at_10": misses10,
    }


def eval_paraphrase_suite(db: Session, cases: list[dict], mode: str, encoder, reranker) -> dict:
    api_mode = "hybrid_rerank" if mode == "hybrid_feature_rerank" else mode
    # Single warm-up query
    first_c = cases[0]
    source_service.search(
        db, first_c["question"], limit=10,
        tax_type=norm_tax(first_c.get("tax_type_override") or first_c.get("tax_type")),
        tax_period=first_c.get("tax_period_override") or first_c.get("tax_period"),
        mode=api_mode, encoder=encoder, reranker=reranker,
    )

    hit1 = hit5 = hit10 = 0
    rr_list: list[float] = []
    latencies: list[float] = []
    by_cat: dict[str, dict[str, int]] = defaultdict(lambda: {"h5": 0, "h10": 0, "n": 0})
    details = []

    for c in cases:
        tt = norm_tax(c.get("tax_type_override") or c.get("tax_type"))
        tp = c.get("tax_period_override") or c.get("tax_period")
        acc = set(c["acceptable_stable_ids"])

        t0 = time.perf_counter_ns()
        hits = [
            chunk_sid(ch)
            for ch, _ in source_service.search(
                db, c["question"], limit=10, tax_type=tt, tax_period=tp,
                mode=api_mode, encoder=encoder, reranker=reranker,
            )
        ]
        latencies.append((time.perf_counter_ns() - t0) / 1_000_000)

        rank = next((i for i, s in enumerate(hits, 1) if s in acc), None)
        cat = c["category"]
        by_cat[cat]["n"] += 1
        if rank == 1:
            hit1 += 1
        if rank is not None and rank <= 5:
            hit5 += 1
            by_cat[cat]["h5"] += 1
        if rank is not None and rank <= 10:
            hit10 += 1
            by_cat[cat]["h10"] += 1
        rr_list.append(1.0 / rank if rank is not None else 0.0)
        details.append({
            "case_id": c["case_id"],
            "category": cat,
            "best_rank": rank,
            "top3": hits[:3],
        })

    n = len(cases)
    return {
        "total_cases": n,
        "hit_at_1": f"{hit1}/{n}",
        "recall_at_1": round(hit1 / n, 4),
        "hit_at_5": f"{hit5}/{n}",
        "recall_at_5": round(hit5 / n, 4),
        "hit_at_10": f"{hit10}/{n}",
        "recall_at_10": round(hit10 / n, 4),
        "mrr_at_10": round(statistics.mean(rr_list), 4),
        "median_ms": round(statistics.median(latencies), 2),
        "p95_ms": round(percentile(latencies, 0.95) or 0.0, 2),
        "by_category": {
            cat: {
                "recall_at_5": round(v["h5"] / v["n"], 4),
                "recall_at_10": round(v["h10"] / v["n"], 4),
                "hit_at_10": f"{v['h10']}/{v['n']}",
            }
            for cat, v in sorted(by_cat.items())
        },
        "cases": details,
    }


def eval_scrum60_suite(db: Session, questions: list[dict], mode: str, encoder, reranker) -> dict:
    api_mode = "hybrid_rerank" if mode == "hybrid_feature_rerank" else mode
    exact_ok = exact_tot = art_ok = art_tot = 0
    notable = {}
    for item in questions:
        q = item["question"]
        facts = item.get("material_facts") or ""
        rq = f"{q}\n{facts}".strip() if facts else q
        tt = norm_tax(item.get("tax_type"))
        tp = item.get("tax_period") or None
        hits = [
            chunk_sid(ch)
            for ch, _ in source_service.search(
                db, rq, limit=None, tax_type=tt, tax_period=tp, facts=facts,
                mode=api_mode, encoder=encoder, reranker=reranker,
            )
        ]
        if item["id"] in ("Q02", "Q24", "Q26", "Q27", "Q28"):
            notable[item["id"]] = hits[:5]
        for exp in item.get("expected_sources") or []:
            if "::" in exp:
                exact_tot += 1
                if exp in hits:
                    exact_ok += 1
            elif " - Điều " in exp and exp.split(" - Điều ", 1)[1].strip()[:1].isdigit():
                art_tot += 1
                doc_code, art_part = exp.split(" - Điều ", 1)
                prefix = f"{doc_code.strip()}::D{art_part.strip()}::"
                if any(s.startswith(prefix) for s in hits):
                    art_ok += 1
            else:
                art_tot += 1
                doc_code = exp.split(" - ")[0].strip()
                if any(s.startswith(f"{doc_code}::") for s in hits):
                    art_ok += 1
    return {
        "exact_stable_id": f"{exact_ok}/{exact_tot}",
        "article_or_doc": f"{art_ok}/{art_tot}",
        "notable_top5": notable,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--embedding-model", default=DEFAULT_EMBEDDING_MODEL)
    parser.add_argument("--reranker-model", default=DEFAULT_RERANKER_MODEL)
    parser.add_argument("--use-feature-reranker", action="store_true")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    cache_dir = ROOT.parent / "VN-tax-model-cache"
    vector_cache_path = cache_dir / "v22_minilm_vectors.npz"
    settings.retrieval_vector_cache_path = str(vector_cache_path)

    encoder = FastEmbedEncoder(model_name=args.embedding_model, cache_dir=cache_dir)
    reranker = (
        FeatureReranker()
        if args.use_feature_reranker
        else FastEmbedCrossEncoderReranker(model_name=args.reranker_model, cache_dir=cache_dir)
    )

    scrum50_cases, scrum50_groups = load_scrum50()
    paraphrase_data = json.loads(PARAPHRASE_PATH.read_text(encoding="utf-8"))
    paraphrase_cases = paraphrase_data["cases"]
    scrum60_questions = load_scrum60()

    with tempfile.TemporaryDirectory(prefix="ai01_bench_") as tmp:
        engine = create_engine(URL.create("sqlite", database=str(Path(tmp) / "v22.sqlite3")))
        try:
            Base.metadata.create_all(bind=engine)
            snap = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
            with Session(engine) as db:
                for payload in snapshot_payloads(snap, "2026-12-28"):
                    ingest_legal_document(db, payload)
                db.commit()

                # Pre-embed full v2.2 corpus once and record cold embedding time
                source_service._RETRIEVER_CACHE.clear()
                source_service._SEMANTIC_CACHE.clear()
                t_cold = time.perf_counter()
                all_chunks = source_service.load_search_candidates(db)
                all_passages = source_service._chunks_to_passages(all_chunks)
                source_service._get_semantic_retriever(db, all_passages, all_chunks, encoder)
                cold_index_sec = round(time.perf_counter() - t_cold, 2)

                feature_rr = FeatureReranker()
                report_modes = {}
                for mode in MODES:
                    print(f"Running mode: {mode} ...", flush=True)
                    active_rr = feature_rr if mode == "hybrid_feature_rerank" else reranker
                    report_modes[mode] = {
                        "scrum50_29_cases": eval_scrum50_suite(db, scrum50_cases, scrum50_groups, mode, encoder, active_rr),
                        "paraphrase_24_cases": eval_paraphrase_suite(db, paraphrase_cases, mode, encoder, active_rr),
                        "scrum60_30_questions": eval_scrum60_suite(db, scrum60_questions, mode, encoder, active_rr),
                    }
        finally:
            engine.dispose()

    git_rev = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=str(ROOT)).decode().strip()
    output = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_revision": git_rev,
        "snapshot": "snapshot_v2.2.json (12 docs, 2028 chunks)",
        "embedding_model": encoder.model_name,
        "reranker_model": reranker.model_name,
        "corpus_embed_seconds": cold_index_sec,
        "modes": report_modes,
    }
    out_file = OUTPUT_DIR / "results_hybrid_v22.json"
    out_file.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n=== M AI 01 SUMMARY (corpus embed/load: {cold_index_sec}s) ===")
    for mode in MODES:
        s50 = report_modes[mode]["scrum50_29_cases"]
        p24 = report_modes[mode]["paraphrase_24_cases"]
        q60 = report_modes[mode]["scrum60_30_questions"]
        print(
            f"{mode:13s} | "
            f"SCRUM50 R@5={s50['matched_5']} R@10={s50['matched_10']} MRR={s50['mrr_at_10']:.4f} ({s50['median_ms']}ms) | "
            f"PARA24 R@1={p24['hit_at_1']} R@5={p24['hit_at_5']} R@10={p24['hit_at_10']} MRR={p24['mrr_at_10']:.4f} ({p24['median_ms']}ms) | "
            f"Q60 id={q60['exact_stable_id']} art={q60['article_or_doc']}"
        )


if __name__ == "__main__":
    main()
