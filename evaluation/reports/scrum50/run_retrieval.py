"""Replay SCRUM-50 retrieval against the v2.0-scrum49 JSON snapshot."""

import argparse
import csv
import hashlib
import json
import math
import platform
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from unicodedata import normalize
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from ai_engine.retrieval.bm25 import BM25Retriever


REPORT_DIR = Path(__file__).resolve().parent
DEFAULT_SNAPSHOT = Path(r"C:\Users\hiend\Downloads\snapshot_v2.0-scrum49.json")
DEFAULT_ISSUES = Path(r"C:\Users\hiend\Downloads\issues_v2.0-scrum49.json")
DEFAULT_BENCHMARK = ROOT / "evaluation/datasets/legal_pilot/benchmark.json"
DEFAULT_PASSAGES = ROOT / "evaluation/datasets/legal_pilot/passages.csv"
DEFAULT_SOURCES = ROOT / "evaluation/datasets/legal_pilot/sources.json"
DEFAULT_ACCEPTANCE = ROOT / "data_pipeline/local_data/snapshots/acceptance_3_questions_v2.0-scrum49.md"
DEFAULT_MAPPING = ROOT / "data_pipeline/local_data/snapshots/test_cases_10_mapping_v2.0-scrum49.md"
DATA_COMMIT = "884b5940988dccff0ce168a933e0aef6fa5ab583"
ACCEPTANCE_PLAN_COMMIT = "1a6e5b33c522ba4a3586f48eda52e1f788c42783"
ACCEPTANCE_PLAN_PATH = "docs/integration/SCRUM-51-TEST-PLAN.md"
ACCEPTANCE_PLAN_SHA256 = "6db38c440d1f1b00a5078dfc4e8ff99e7eee7fb02646469f84f967f06b70e60c"
TIMEZONE = ZoneInfo("Asia/Bangkok")
TAX_TYPE_MAP = {"VAT": "VAT", "CIT": "TNDN", "PIT": "TNCN", "TNDN": "TNDN", "TNCN": "TNCN"}
REPEATS = 10

ACCEPTANCE_CASES = [
    {
        "case_id": "SCRUM50-ACC-01",
        "case_type": "acceptance",
        "question": "Các nhóm hàng hóa tại điểm a khoản 1 Điều 9 Luật 48/2024/QH15 là những nhóm nào?",
        "query_source": "Verbatim Q01 from SCRUM-51-TEST-PLAN.md at commit 1a6e5b33c522ba4a3586f48eda52e1f788c42783.",
        "category": "VAT",
        "tax_period": "2026",
        "as_of": None,
        "required_evidence": [{
            "evidence_id": "A1-D9-K1-Pa",
            "description": "Điểm a, Khoản 1, Điều 9 Luật 48/2024/QH15",
            "doc_code": "48/2024/QH15",
            "acceptable_stable_ids": ["48/2024/QH15::D9::K1::Pa"],
            "mapping_mode": "scrum51_acceptance_stable_id",
        }],
    },
    {
        "case_id": "SCRUM50-ACC-02",
        "case_type": "acceptance",
        "question": "Doanh nghiệp giả lập mua nguyên liệu tháng 8/2025 cần kiểm tra những điều kiện nào để được khấu trừ thuế GTGT đầu vào?",
        "query_source": "Verbatim Q02 from SCRUM-51-TEST-PLAN.md at commit 1a6e5b33c522ba4a3586f48eda52e1f788c42783.",
        "query_context": "Doanh nghiệp áp dụng phương pháp khấu trừ. Nguyên liệu mua trong nước phục vụ sản xuất, kinh doanh hàng hóa chịu thuế GTGT. Chưa xác nhận tình trạng hóa đơn, giá trị giao dịch và chứng từ thanh toán.",
        "query_context_source": "Q02 factual scenario from SCRUM-51-TEST-PLAN.md; legal references and expected stable IDs are excluded from the query context.",
        "category": "VAT",
        "tax_period": "2025-08",
        "as_of": None,
        "required_evidence": [
            {
                "evidence_id": "A2-K1-Pa",
                "description": "Khoản 1, Điều 14 Luật 48/2024/QH15",
                "doc_code": "48/2024/QH15",
                "acceptable_stable_ids": ["48/2024/QH15::D14::K1::Pa"],
                "mapping_mode": "scrum51_acceptance_stable_id",
            },
            {
                "evidence_id": "A2-K2-Pa",
                "description": "Điểm a, Khoản 2, Điều 14 Luật 48/2024/QH15",
                "doc_code": "48/2024/QH15",
                "acceptable_stable_ids": ["48/2024/QH15::D14::K2::Pa"],
                "mapping_mode": "scrum51_acceptance_stable_id",
            },
            {
                "evidence_id": "A2-K2-Pb",
                "description": "Điểm b, Khoản 2, Điều 14 Luật 48/2024/QH15",
                "doc_code": "48/2024/QH15",
                "acceptable_stable_ids": ["48/2024/QH15::D14::K2::Pb"],
                "mapping_mode": "scrum51_acceptance_stable_id",
            },
            {
                "evidence_id": "A2-K3-P0",
                "description": "Khoản 3, Điều 14 Luật 48/2024/QH15",
                "doc_code": "48/2024/QH15",
                "acceptable_stable_ids": ["48/2024/QH15::D14::K3::P0"],
                "mapping_mode": "scrum51_acceptance_stable_id",
            },
            {
                "evidence_id": "A2-K4-P0",
                "description": "Khoản 4, Điều 14 Luật 48/2024/QH15",
                "doc_code": "48/2024/QH15",
                "acceptable_stable_ids": ["48/2024/QH15::D14::K4::P0"],
                "mapping_mode": "scrum51_acceptance_stable_id",
            },
        ],
    },
    {
        "case_id": "SCRUM50-ACC-03",
        "case_type": "acceptance",
        "question": "Theo khoản 1–2 Điều 29 Luật 109/2025/QH15, ngày hiệu lực chung của Luật và kỳ áp dụng đối với thu nhập từ tiền lương, tiền công của cá nhân cư trú là khi nào?",
        "query_source": "Verbatim Q03 from SCRUM-51-TEST-PLAN.md at commit 1a6e5b33c522ba4a3586f48eda52e1f788c42783.",
        "category": "TNCN",
        "tax_period": "2026",
        "as_of": None,
        "required_evidence": [
            {
                "evidence_id": "A3-K1-P0",
                "description": "Khoản 1, Điều 29 Luật 109/2025/QH15",
                "doc_code": "109/2025/QH15",
                "acceptable_stable_ids": ["109/2025/QH15::D29::K1::P0"],
                "mapping_mode": "scrum51_acceptance_stable_id",
            },
            {
                "evidence_id": "A3-K2-P0",
                "description": "Khoản 2, Điều 29 Luật 109/2025/QH15",
                "doc_code": "109/2025/QH15",
                "acceptable_stable_ids": ["109/2025/QH15::D29::K2::P0"],
                "mapping_mode": "scrum51_acceptance_stable_id",
            },
        ],
    },
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def normalized_sha256(data: bytes) -> str:
    return sha256(data.replace(b"\r\n", b"\n"))


def json_file(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def git_text(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True, encoding="utf-8").strip()


def clean(value) -> str:
    if value is None:
        return ""
    return normalize("NFC", str(value)).strip()


def normalized_content(value: str) -> str:
    return " ".join(normalize("NFC", value or "").split())


def parse_day(value):
    if value in (None, ""):
        return None
    return date.fromisoformat(str(value)[:10])


def period_bounds(value):
    if not value:
        return None
    value = value.strip()
    if re.fullmatch(r"\d{4}", value):
        year = int(value)
        return date(year, 1, 1), date(year, 12, 31)
    if re.fullmatch(r"\d{4}-\d{2}", value):
        year, month = map(int, value.split("-"))
        import calendar
        return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])
    if re.fullmatch(r"\d{4}-Q[1-4]", value):
        year, quarter = int(value[:4]), int(value[-1])
        month = quarter * 3
        import calendar
        return date(year, month - 2, 1), date(year, month, calendar.monthrange(year, month)[1])
    raise ValueError(f"Invalid tax period: {value}")


def flatten_snapshot(snapshot):
    passages = []
    for document in snapshot["documents"]:
        for chunk in document["chunks"]:
            clause_number = chunk.get("clause_number")
            passage = {
                "passage_id": chunk["stable_id"],
                "text": chunk["content"],
                "legal_identifier": document["doc_code"],
                "article_number": clean(chunk.get("article_number")),
                "clause_number": "0" if clause_number in (None, "", 0, "0") else str(clause_number),
                "point_letter": clean(chunk.get("point_letter")),
                "source_page": chunk.get("source_page"),
                "tax_types": chunk.get("tax_types") or document.get("tax_types") or [],
                "effective_date": chunk.get("effective_date") or document.get("effective_date"),
                "expiry_date": chunk.get("expiry_date"),
                "document_expiry_date": document.get("expiry_date"),
                "hierarchy_level": document.get("hierarchy_level", 999),
                "doc_type": document.get("doc_type"),
                "doc_code": document["doc_code"],
            }
            passages.append(passage)
    return passages


def filter_candidates(passages, tax_type=None, tax_period=None, as_of=None):
    bounds = period_bounds(tax_period) if tax_period else None
    if not bounds and as_of:
        day = parse_day(as_of)
        bounds = (day, day)
    start, end = bounds if bounds else (None, None)
    result = []
    for passage in passages:
        if tax_type and tax_type not in set(passage["tax_types"]):
            continue
        if bounds:
            effective = parse_day(passage.get("effective_date"))
            document_expiry = parse_day(passage.get("document_expiry_date"))
            chunk_expiry = parse_day(passage.get("expiry_date"))
            if effective is not None and effective > end:
                continue
            if document_expiry is not None and document_expiry <= start:
                continue
            if chunk_expiry is not None and chunk_expiry <= start:
                continue
        result.append(passage)
    return result


def summarize(samples):
    ordered = sorted(samples)
    return {
        "min_ms": round(ordered[0], 3),
        "median_ms": round(median(ordered), 3),
        "p95_ms": round(ordered[math.ceil(0.95 * len(ordered)) - 1], 3),
        "max_ms": round(ordered[-1], 3),
    }


def build_pilot_id_map(old_rows, passages):
    index = {}
    for passage in passages:
        key = (
            clean(passage["doc_code"]),
            clean(passage["article_number"]),
            clean(passage["clause_number"]),
            clean(passage["point_letter"]),
            clean(passage["source_page"]),
        )
        index.setdefault(key, []).append(passage)

    mapping = {}
    output_rows = []
    for old in old_rows:
        key = (
            clean(old["legal_identifier"]),
            clean(old["article"]),
            clean(old["clause"] if old["clause"] else "0"),
            clean(old["point"]),
            clean(old["pdf_page"]),
        )
        candidates = index.get(key, [])
        exact = [p for p in candidates if normalized_content(old["content"]) == normalized_content(p["text"])]
        if len(exact) == 1:
            chosen, basis = exact[0], "exact_metadata_and_content"
        elif len(candidates) == 1:
            chosen, basis = candidates[0], "unique_legal_metadata_page_content_changed"
        else:
            chosen, basis = None, "missing_or_ambiguous_mapping"
        if chosen:
            mapping[str(old["passage_id"])] = chosen["passage_id"]
        output_rows.append({
            "old_passage_id": str(old["passage_id"]),
            "stable_id": chosen["passage_id"] if chosen else "",
            "mapping_basis": basis,
            "exact_content_match": bool(exact),
            "candidate_count": len(candidates),
            "legal_identifier": old["legal_identifier"],
            "article": old["article"],
            "clause": old["clause"],
            "point": old["point"],
            "pdf_page": old["pdf_page"],
        })
    return mapping, output_rows


def map_pilot_evidence(case, old_to_new, old_rows_by_id, source_id_to_doc, snapshot_doc_ids):
    result = []
    for item in case.get("required_evidence", []):
        old_ids = [str(v) for v in item["acceptable_passage_ids"]]
        broad_scope = item.get("description", "").startswith("Một đoạn thuộc ")
        if broad_scope:
            doc_code = source_id_to_doc.get(item.get("source_id"))
            accepted = sorted(pid for pid, record in snapshot_doc_ids.items() if record == doc_code)
            mapping_mode = "any_passage_in_named_document"
        else:
            doc_code = old_rows_by_id[old_ids[0]]["legal_identifier"] if old_ids and old_ids[0] in old_rows_by_id else None
            accepted = sorted({old_to_new[pid] for pid in old_ids if pid in old_to_new})
            mapping_mode = "old_pilot_id_to_unique_snapshot_stable_id"
        result.append({
            "evidence_id": item["evidence_id"],
            "source_id": item.get("source_id"),
            "description": item.get("description"),
            "doc_code": doc_code,
            "old_passage_ids": old_ids,
            "acceptable_stable_ids": accepted,
            "unmapped_old_ids": [pid for pid in old_ids if pid not in old_to_new] if not broad_scope else [],
            "mapping_mode": mapping_mode,
        })
    return result


def run_case(case, passages, registry_ids, repeats):
    category = case.get("category") or case.get("tax_type")
    tax_type = TAX_TYPE_MAP.get(category, category)
    query_context = case.get("query_context", "")
    search_query = " ".join(part for part in (case["question"], query_context) if part)
    samples = []
    final_candidates = []
    final_retriever = None
    final_hits = []
    for _ in range(repeats):
        started = perf_counter_ns()
        candidates = filter_candidates(passages, tax_type, case.get("tax_period"), case.get("as_of"))
        filtered = perf_counter_ns()
        retriever = BM25Retriever(candidates)
        built = perf_counter_ns()
        hits = retriever.search(search_query, limit=10)
        finished = perf_counter_ns()
        samples.append({
            "candidate_filter_ms": (filtered - started) / 1e6,
            "index_build_ms": (built - filtered) / 1e6,
            "rank_ms": (finished - built) / 1e6,
            "total_ms": (finished - started) / 1e6,
        })
        final_candidates, final_retriever, final_hits = candidates, retriever, hits

    candidate_ids = {p["passage_id"] for p in final_candidates}
    top_ids = [hit["passage_id"] for hit in final_hits]
    all_hits = final_retriever.search(search_query, limit=len(final_candidates))
    ranking = {hit["passage_id"]: rank for rank, hit in enumerate(all_hits, start=1)}
    diagnostics = []
    for evidence in case.get("required_evidence", []):
        accepted = set(evidence.get("acceptable_stable_ids", []))
        found_top = accepted.intersection(top_ids)
        eligible = accepted.intersection(candidate_ids)
        if found_top:
            family, detail = "retrieved", "in_top10"
        elif not accepted or not accepted.intersection(registry_ids):
            family, detail = "missing_source", "no_acceptable_stable_id_in_snapshot"
        elif not eligible:
            family, detail = "filtered_out", "acceptable_source_excluded_by_category_or_date_filter"
        elif any(pid in ranking for pid in eligible):
            family, detail = "ranking_error", "acceptable_source_ranked_below_top10"
        else:
            family, detail = "ranking_error", "acceptable_source_has_no_token_or_reference_match"
        best_rank = min((ranking[pid] for pid in accepted if pid in ranking), default=None)
        diagnostics.append({
            "evidence_id": evidence["evidence_id"],
            "source_id": evidence.get("source_id"),
            "description": evidence.get("description"),
            "doc_code": evidence.get("doc_code"),
            "mapping_mode": evidence.get("mapping_mode"),
            "acceptable_stable_ids": sorted(accepted),
            "unmapped_old_ids": evidence.get("unmapped_old_ids", []),
            "found_in_top10": bool(found_top),
            "best_rank": best_rank,
            "failure_family": family,
            "failure_detail": detail,
        })
    matched = sum(item["found_in_top10"] for item in diagnostics)
    evidence_count = len(diagnostics)
    top10 = []
    by_id = {p["passage_id"]: p for p in final_candidates}
    for rank, hit in enumerate(final_hits, start=1):
        p = by_id[hit["passage_id"]]
        top10.append({
            "rank": rank,
            "stable_id": hit["passage_id"],
            "score": hit["score"],
            "doc_code": p["doc_code"],
            "tax_types": p["tax_types"],
            "article_number": p["article_number"],
            "clause_number": p["clause_number"],
            "point_letter": p["point_letter"],
            "source_page": p["source_page"],
        })
    timing = {key: summarize([sample[key] for sample in samples]) for key in samples[0]} if samples else {}
    return {
        "case_id": case["case_id"],
        "case_type": case["case_type"],
        "question": case["question"],
        "query_context": query_context or None,
        "query_context_source": case.get("query_context_source"),
        "search_query": search_query,
        "query_source": case.get("query_source"),
        "category": category,
        "tax_filter_applied": tax_type,
        "tax_period": case.get("tax_period"),
        "as_of": case.get("as_of"),
        "candidate_count": len(final_candidates),
        "retrieved_stable_ids": top_ids,
        "top10": top10,
        "required_evidence_count": evidence_count,
        "matched_evidence_count": matched,
        "recall_at_10": matched / evidence_count if evidence_count else None,
        "evidence_diagnostics": diagnostics,
        "timing_samples": samples,
        "timing_summary": timing,
    }


def write_csv(path: Path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def build_markdown(report):
    summary = report["summary"]
    lines = [
        "# SCRUM-50 — Truy hồi offline trên snapshot v2.0-scrum49",
        "",
        f"- Thời điểm chạy: `{report['run_started_at']}` đến `{report['run_finished_at']}` (Asia/Bangkok)",
        f"- Commit mã trong workspace: `{report['code_commit']}`",
        f"- Commit dữ liệu: `{report['data_commit']}`",
        f"- Nguồn câu nghiệm thu: `{report['acceptance_plan_source']['path']}` tại commit `{report['acceptance_plan_source']['commit']}`",
        f"- Snapshot: `{report['dataset_version']}` — {report['snapshot_chunk_count']:,} đoạn, SHA-256 `{report['snapshot_sha256_lf']}` (LF chuẩn hóa)",
        f"- Tệp snapshot người dùng gửi, SHA-256 nguyên trạng: `{report['snapshot_sha256_raw']}`",
        f"- Phạm vi: JSON snapshot cục bộ; không truy cập DB chung, không tính thời gian mạng/API.",
        "",
        "## Kết quả",
        "",
        f"- Pilot: {summary['pilot_matched_groups']}/{summary['pilot_required_groups']} nhóm căn cứ trong top 10; macro Recall@10 `{summary['pilot_macro_recall_at_10']:.1%}` trên {summary['pilot_case_count']} câu.",
        f"- 3 câu nghiệm thu Q01–Q03 (nguyên văn từ kế hoạch SCRUM-51): {summary['acceptance_matched_groups']}/{summary['acceptance_required_groups']} nhóm căn cứ trong top 10.",
        f"- Kiểm tra lọc AT-05: {summary['filter_assertions_passed']}/{summary['filter_assertions_total']} điều kiện lọc đạt.",
        f"- Vấn đề ghi nhận: thiếu nguồn {summary['failure_counts']['missing_source']}; bị lọc ngoài dự kiến {summary['failure_counts']['filtered_out']}; lỗi xếp hạng {summary['failure_counts']['ranking_error']}.",
        f"- Thời gian mỗi truy vấn (lọc ứng viên + dựng chỉ mục + xếp hạng, 10 lần/câu): median `{summary['latency_total_ms']['median_ms']:.3f} ms`, p95 `{summary['latency_total_ms']['p95_ms']:.3f} ms`; thời gian nạp snapshot `{report['snapshot_load_ms']:.3f} ms`.",
        "",
        "## Theo câu",
        "",
        "| Ca | Nhóm | Ứng viên | Căn cứ top 10 | Recall@10 | Median ms | P95 ms |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for case in report["cases"]:
        timing = case["timing_summary"].get("total_ms", {})
        recall = case["recall_at_10"]
        recall_text = f"{recall:.1%}" if recall is not None else "n/a"
        lines.append(
            f"| {case['case_id']} | {case['case_type']} | {case['candidate_count']} | "
            f"{case['matched_evidence_count']}/{case['required_evidence_count']} | "
            f"{recall_text} | "
            f"{timing.get('median_ms', 0):.3f} | {timing.get('p95_ms', 0):.3f} |"
        )
    lines.extend(["", "## Đối chiếu ID và giới hạn", ""])
    lines.append(
        f"Bảng pilot cũ có {report['pilot_id_mapping']['old_passage_count']} ID. "
        f"{report['pilot_id_mapping']['exact_content_match_count']} ID khớp cả nội dung; "
        f"{report['pilot_id_mapping']['metadata_only_count']} ID ghép duy nhất theo văn bản/Điều/Khoản/Điểm/trang nhưng nội dung đã khác. "
        "Hai câu chỉ hỏi số hiệu văn bản dùng toàn bộ stable_id của văn bản, theo quy tắc trong README pilot."
    )
    lines.append("")
    lines.append("Ba câu nghiệm thu được dùng nguyên văn từ kế hoạch SCRUM-51; 8 stable ID cần có cũng được đối chiếu với tài liệu đó và snapshot. Các kịch bản AT-05 kiểm tra bộ lọc ngày.")
    lines.append("Q02 được truy hồi kèm dữ kiện tình huống đã cung cấp (phương pháp khấu trừ, nguyên liệu trong nước dùng cho hoạt động chịu thuế, chưa xác nhận hóa đơn và thanh toán); các căn cứ pháp lý kỳ vọng không được đưa vào câu truy vấn.")
    lines.append("")
    lines.append("Tình huống khấu trừ VAT còn thiếu dữ kiện về hóa đơn, thanh toán, mục đích sử dụng và nguồn hướng dẫn mới. Kết quả truy hồi không đủ để kết luận doanh nghiệp giả lập được khấu trừ; báo cáo chỉ đo khả năng tìm nguồn.")
    lines.append("")
    lines.append("## Nhóm căn cứ chưa vào top 10")
    lines.append("")
    lines.append("| Ca | Evidence | Phân loại | Thứ hạng tốt nhất | Stable ID cần kiểm tra |")
    lines.append("|---|---|---|---:|---|")
    for case in report["cases"]:
        for item in case["evidence_diagnostics"]:
            if item["found_in_top10"]:
                continue
            stable_id = ", ".join(item["acceptable_stable_ids"][:2])
            if len(item["acceptable_stable_ids"]) > 2:
                stable_id += f" (+{len(item['acceptable_stable_ids']) - 2} ID)"
            lines.append(
                f"| {case['case_id']} | {item['evidence_id']} | {item['failure_family']} / {item['failure_detail']} | "
                f"{item['best_rank'] if item['best_rank'] is not None else '—'} | {stable_id or '—'} |"
            )
    lines.append("")
    lines.append("## Nguồn còn thiếu đã biết")
    lines.append("")
    for gap in report["known_source_gaps"]:
        lines.append(f"- **{gap['gap_id']} — {gap['source_type']}:** {gap['description']}")
    lines.append("")
    lines.append("Các câu pilot đang ở trạng thái DRAFT. Kết quả này không phải nghiệm thu chính thức trên DB chung.")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=DEFAULT_SNAPSHOT)
    parser.add_argument("--issues", type=Path, default=DEFAULT_ISSUES)
    parser.add_argument("--benchmark", type=Path, default=DEFAULT_BENCHMARK)
    parser.add_argument("--passages", type=Path, default=DEFAULT_PASSAGES)
    parser.add_argument("--sources", type=Path, default=DEFAULT_SOURCES)
    parser.add_argument("--acceptance", type=Path, default=DEFAULT_ACCEPTANCE)
    parser.add_argument("--mapping", type=Path, default=DEFAULT_MAPPING)
    parser.add_argument("--repeats", type=int, default=REPEATS)
    args = parser.parse_args()
    if not 1 <= args.repeats <= 100:
        parser.error("--repeats must be between 1 and 100")

    run_started = datetime.now(TIMEZONE)
    snapshot_bytes = args.snapshot.read_bytes()
    snapshot_start = perf_counter_ns()
    snapshot = json.loads(snapshot_bytes.decode("utf-8-sig"))
    passages = flatten_snapshot(snapshot)
    snapshot_load_ms = (perf_counter_ns() - snapshot_start) / 1e6
    issues_bytes = args.issues.read_bytes()
    issues = json.loads(issues_bytes.decode("utf-8-sig"))
    benchmark_bytes = args.benchmark.read_bytes()
    benchmark = json.loads(benchmark_bytes.decode("utf-8-sig"))
    old_rows = list(csv.DictReader(args.passages.open(encoding="utf-8-sig", newline="")))
    sources = json_file(args.sources)
    source_id_to_doc = {item["source_id"]: item["document"]["doc_code"] for item in sources}
    old_rows_by_id = {str(row["passage_id"]): row for row in old_rows}
    pilot_map, mapping_rows = build_pilot_id_map(old_rows, passages)
    stable_ids = {p["passage_id"] for p in passages}
    if snapshot.get("summary", {}).get("snapshot_version") != "v2.0-scrum49":
        raise ValueError("Unexpected snapshot_version")
    if len(passages) != 1676 or len(stable_ids) != len(passages):
        raise ValueError(f"Snapshot count/ID check failed: {len(passages)} passages, {len(stable_ids)} unique stable IDs")
    if not isinstance(issues.get("segment_issues"), list):
        raise ValueError("issues.segment_issues must be a list")
    if len(issues["segment_issues"]) != 0:
        raise ValueError(f"Snapshot contains {len(issues['segment_issues'])} segment issues")

    snapshot_doc_ids = {p["passage_id"]: p["doc_code"] for p in passages}
    acceptance_text = args.acceptance.read_text(encoding="utf-8-sig")
    legacy_acceptance_ids = set(re.findall(r"`([^`]+::D\d+::K\d+::P[^`]+)`", acceptance_text))
    mapping_text = args.mapping.read_text(encoding="utf-8-sig")
    mapping_ids = set(re.findall(r"`([^`]+::D\d+::K\d+::P[^`]+)`", mapping_text))
    acceptance_plan_bytes = subprocess.check_output(
        ["git", "show", f"{ACCEPTANCE_PLAN_COMMIT}:{ACCEPTANCE_PLAN_PATH}"], cwd=ROOT
    )
    if sha256(acceptance_plan_bytes) != ACCEPTANCE_PLAN_SHA256:
        raise ValueError("SCRUM-51 acceptance plan does not match its recorded commit/hash")
    acceptance_plan_text = acceptance_plan_bytes.decode("utf-8")
    acceptance_plan_ids = {
        stable_id
        for case in ACCEPTANCE_CASES
        for evidence in case["required_evidence"]
        for stable_id in evidence["acceptable_stable_ids"]
    }
    for case in ACCEPTANCE_CASES:
        if case["question"] not in acceptance_plan_text:
            raise ValueError(f"{case['case_id']} question does not match the recorded acceptance plan")
        for evidence in case["required_evidence"]:
            for stable_id in evidence["acceptable_stable_ids"]:
                if stable_id not in acceptance_plan_text:
                    raise ValueError(f"{case['case_id']} stable ID is missing from the recorded acceptance plan: {stable_id}")
    for label, ids in (
        ("legacy acceptance mapping", legacy_acceptance_ids),
        ("SCRUM-51 acceptance plan", acceptance_plan_ids),
        ("10-case mapping", mapping_ids),
    ):
        missing = ids - stable_ids
        if missing:
            raise ValueError(f"{label} refers to stable IDs missing from snapshot: {sorted(missing)}")

    acceptance_cases = ACCEPTANCE_CASES
    if [len(case["required_evidence"]) for case in acceptance_cases] != [1, 5, 2]:
        raise ValueError("Acceptance plan must contain 1, 5, and 2 evidence passages")

    pilot_cases = []
    for case in benchmark["cases"]:
        if case.get("answerability") != "answerable":
            continue
        pilot_cases.append({
            **case,
            "case_type": "pilot",
            "query_source": "evaluation/datasets/legal_pilot/benchmark.json (legal-pilot-v1)",
        })
        pilot_cases[-1]["required_evidence"] = map_pilot_evidence(
            case, pilot_map, old_rows_by_id, source_id_to_doc, snapshot_doc_ids
        )

    filter_cases = [
        {
            "case_id": "SCRUM50-AT05-BEFORE-2026-07",
            "case_type": "filter_check",
            "question": "Kiểm tra bộ lọc hiệu lực TNCN cho kỳ thuế 2025.",
            "query_source": "SCRUM-51 AT-05A technical filter scenario; content ranking is not scored.",
            "category": "TNCN",
            "tax_period": "2025",
            "as_of": None,
            "required_evidence": [],
            "expected_included_ids": ["111/2013/TT-BTC::D9::K2::Pa"],
            "expected_excluded_ids": ["109/2025/QH15::D10::K1::Pa"],
        },
        {
            "case_id": "SCRUM50-AT05-ON-2026-07-01",
            "case_type": "filter_check",
            "question": "Kiểm tra bộ lọc hiệu lực TNCN tại ngày 2026-07-01.",
            "query_source": "SCRUM-51 AT-05A technical filter scenario; content ranking is not scored.",
            "category": "TNCN",
            "tax_period": None,
            "as_of": "2026-07-01",
            "required_evidence": [],
            "expected_included_ids": ["109/2025/QH15::D10::K1::Pa"],
        },
    ]

    all_cases = acceptance_cases + filter_cases + pilot_cases
    for case in all_cases:
        referenced_ids = [
            stable_id
            for evidence in case.get("required_evidence", [])
            for stable_id in evidence.get("acceptable_stable_ids", [])
        ]
        referenced_ids.extend(case.get("expected_included_ids", []))
        referenced_ids.extend(case.get("expected_excluded_ids", []))
        missing = [stable_id for stable_id in referenced_ids if stable_id not in stable_ids]
        if missing:
            raise ValueError(f"{case['case_id']} has evidence IDs missing from snapshot: {missing}")
    if len(pilot_cases) != 24:
        raise ValueError(f"Expected 24 pilot cases; found {len(pilot_cases)}")
    unmapped = [row["old_passage_id"] for row in mapping_rows if not row["stable_id"]]
    if unmapped:
        raise ValueError(f"Pilot IDs not uniquely mapped to the new snapshot: {unmapped}")

    registry_ids = stable_ids
    run_start_perf = perf_counter_ns()
    results = [run_case(case, passages, registry_ids, args.repeats) for case in all_cases]
    evaluation_elapsed_ms = (perf_counter_ns() - run_start_perf) / 1e6
    run_finished = datetime.now(TIMEZONE)

    evidence_items = [item for case in results for item in case["evidence_diagnostics"]]
    pilot_results = [case for case in results if case["case_type"] == "pilot"]
    acceptance_results = [case for case in results if case["case_type"] == "acceptance"]
    filter_results = [case for case in results if case["case_type"] == "filter_check"]
    pilot_groups = sum(case["required_evidence_count"] for case in pilot_results)
    pilot_matches = sum(case["matched_evidence_count"] for case in pilot_results)
    pilot_case_recalls = [case["recall_at_10"] for case in pilot_results if case["recall_at_10"] is not None]
    acceptance_groups = sum(case["required_evidence_count"] for case in acceptance_results)
    acceptance_matches = sum(case["matched_evidence_count"] for case in acceptance_results)
    timings = [sample["total_ms"] for case in results for sample in case["timing_samples"]]
    evidence_failure_counts = {
        family: sum(item["failure_family"] == family for item in evidence_items)
        for family in ("missing_source", "filtered_out", "ranking_error")
    }
    known_source_gaps = [
        {
            "gap_id": "ACC-02-MISSING-DECREE",
            "case_id": "SCRUM50-ACC-02",
            "source_type": "Nghị định hướng dẫn",
            "description": "Tài liệu đối chiếu ghi thiếu Nghị định quy định chi tiết Luật 48/2024/QH15 có hiệu lực từ 01/07/2025, cần cho các ngoại lệ về điều kiện thanh toán.",
            "related_stable_ids": ["48/2024/QH15::D14::K2::Pb", "48/2024/QH15::D14::K4::P0"],
            "source_identifier": None,
        },
        {
            "gap_id": "ACC-02-MISSING-CIRCULAR",
            "case_id": "SCRUM50-ACC-02",
            "source_type": "Thông tư hướng dẫn mới",
            "description": "Tài liệu đối chiếu ghi thiếu Thông tư hướng dẫn mới có hiệu lực từ 01/07/2025 cho các trường hợp thanh toán đặc thù.",
            "related_stable_ids": ["48/2024/QH15::D14::K2::Pb", "48/2024/QH15::D14::K4::P0"],
            "source_identifier": None,
        },
    ]
    failure_counts = {
        "missing_source": evidence_failure_counts["missing_source"] + len(known_source_gaps),
        "filtered_out": evidence_failure_counts["filtered_out"],
        "ranking_error": evidence_failure_counts["ranking_error"],
    }
    filter_assertions = []
    for case, result in zip(all_cases, results):
        if case["case_type"] != "filter_check":
            continue
        candidate_ids = {p["passage_id"] for p in filter_candidates(
            passages,
            TAX_TYPE_MAP.get(case.get("category"), case.get("category")),
            case.get("tax_period"),
            case.get("as_of"),
        )}
        assertions = []
        for stable_id in case.get("expected_included_ids", []):
            assertions.append({
                "stable_id": stable_id,
                "expectation": "included_in_candidates",
                "actual": stable_id in candidate_ids,
                "pass": stable_id in candidate_ids,
            })
        for stable_id in case.get("expected_excluded_ids", []):
            assertions.append({
                "stable_id": stable_id,
                "expectation": "excluded_by_date_filter",
                "actual": stable_id not in candidate_ids,
                "pass": stable_id not in candidate_ids,
            })
        filter_assertions.extend(assertions)

    snapshot_lf_hash = normalized_sha256(snapshot_bytes)
    issues_lf_hash = normalized_sha256(issues_bytes)
    benchmark_raw = benchmark_bytes
    passage_raw = args.passages.read_bytes()
    acceptance_raw = args.acceptance.read_bytes()
    mapping_raw = args.mapping.read_bytes()
    try:
        code_commit = git_text("rev-parse", "HEAD")
    except Exception:
        code_commit = "unknown"
    engine_path = ROOT / "ai_engine/retrieval/bm25.py"
    runner_bytes = Path(__file__).read_bytes()
    summary = {
        "pilot_case_count": len(pilot_results),
        "pilot_required_groups": pilot_groups,
        "pilot_matched_groups": pilot_matches,
        "pilot_evidence_recall_at_10": pilot_matches / pilot_groups if pilot_groups else None,
        "pilot_macro_recall_at_10": sum(pilot_case_recalls) / len(pilot_case_recalls) if pilot_case_recalls else None,
        "pilot_status_at_90_percent_threshold": "PASS" if pilot_case_recalls and sum(pilot_case_recalls) / len(pilot_case_recalls) >= 0.9 else "BELOW_THRESHOLD",
        "pilot_threshold_source": "SCRUM-42 pilot report threshold 0.90; pilot cases remain DRAFT.",
        "acceptance_case_count": len(acceptance_results),
        "acceptance_required_groups": acceptance_groups,
        "acceptance_matched_groups": acceptance_matches,
        "acceptance_evidence_recall_at_10": acceptance_matches / acceptance_groups if acceptance_groups else None,
        "filter_assertions_total": len(filter_assertions),
        "filter_assertions_passed": sum(bool(item["pass"]) for item in filter_assertions),
        "failure_counts": failure_counts,
        "evidence_group_failure_counts": evidence_failure_counts,
        "known_missing_source_count": len(known_source_gaps),
        "latency_total_ms": summarize(timings),
        "evaluation_elapsed_ms": round(evaluation_elapsed_ms, 3),
    }
    report = {
        "task": "SCRUM-50",
        "run_mode": "offline_snapshot_replay",
        "run_started_at": run_started.isoformat(timespec="seconds"),
        "run_finished_at": run_finished.isoformat(timespec="seconds"),
        "timezone": "Asia/Bangkok",
        "code_commit": code_commit,
        "retrieval_engine_path": "ai_engine/retrieval/bm25.py",
        "retrieval_engine_sha256": sha256(engine_path.read_bytes()),
        "runner_path": "evaluation/reports/scrum50/run_retrieval.py",
        "runner_sha256": sha256(runner_bytes),
        "python_version": platform.python_version(),
        "rank_bm25_version": __import__("importlib.metadata", fromlist=["version"]).version("rank-bm25"),
        "ranking_mode": "legal_references_with_broad_provision_coverage",
        "repeats_per_case": args.repeats,
        "timing_scope": "In-memory category/date candidate filtering + BM25 index build + top-10 ranking (including broad-query provision coverage where applicable); snapshot read time reported separately; DB/network/API/HTTP excluded.",
        "dataset_version": snapshot["summary"]["snapshot_version"],
        "data_commit": DATA_COMMIT,
        "snapshot_path": str(args.snapshot),
        "snapshot_sha256_raw": sha256(snapshot_bytes),
        "snapshot_sha256_lf": snapshot_lf_hash,
        "snapshot_created_at": snapshot["summary"].get("created_at"),
        "snapshot_document_count": len(snapshot["documents"]),
        "snapshot_chunk_count": len(passages),
        "unique_stable_id_count": len(stable_ids),
        "failed_document_count": snapshot["summary"].get("failed_documents"),
        "segment_issue_count": len(issues["segment_issues"]),
        "issues_file_sha256_raw": sha256(issues_bytes),
        "issues_file_sha256_lf": issues_lf_hash,
        "benchmark_version": benchmark.get("benchmark_version"),
        "benchmark_case_count": len(benchmark["cases"]),
        "benchmark_sha256": sha256(benchmark_raw),
        "legacy_passages_count": len(old_rows),
        "legacy_passages_sha256": sha256(passage_raw),
        "acceptance_mapping_sha256": sha256(acceptance_raw),
        "acceptance_plan_source": {
            "commit": ACCEPTANCE_PLAN_COMMIT,
            "path": ACCEPTANCE_PLAN_PATH,
            "sha256": ACCEPTANCE_PLAN_SHA256,
        },
        "test_case_mapping_sha256": sha256(mapping_raw),
        "snapshot_load_ms": round(snapshot_load_ms, 3),
        "taxonomy_mapping": TAX_TYPE_MAP,
        "status_note": "This run uses the exact supplied snapshot file. It does not verify or query Luan's shared database.",
        "query_wording_note": "Acceptance Q01-Q03 use verbatim wording from the SCRUM-51 test plan at the recorded immutable commit. Q02 retrieval also includes the scenario's stated facts but excludes expected legal references/IDs. AT-05 is a date-filter-only check; evidence inclusion is scored as candidate filtering, not top-10 content ranking.",
        "known_acceptance_gaps": [
            "Q02 uses the case facts in the test plan; it still lacks verified invoice/import proof, payment records, taxable-use allocation, and information on prohibited conduct needed for a legal conclusion.",
            "Snapshot mapping notes say the implementing decree/circular for Law 48/2024 effective in 2025 is missing; those special payment exceptions cannot be verified from retrieval alone.",
            "Acceptance evidence IDs were taken from the SCRUM-51 plan and checked against the snapshot; the 10-case mapping was also checked. No direct messaging channel for Dan is available in this workspace.",
        ],
        "known_source_gaps": known_source_gaps,
        "pilot_id_mapping": {
            "old_passage_count": len(mapping_rows),
            "mapped_count": sum(bool(row["stable_id"]) for row in mapping_rows),
            "exact_content_match_count": sum(row["exact_content_match"] for row in mapping_rows),
            "metadata_only_count": sum(row["mapping_basis"] == "unique_legal_metadata_page_content_changed" for row in mapping_rows),
            "unmapped_count": sum(not row["stable_id"] for row in mapping_rows),
        },
        "acceptance_stable_id_check": {
            "document_id_count": len(acceptance_plan_ids),
            "present_in_snapshot_count": len(acceptance_plan_ids & stable_ids),
        },
        "legacy_acceptance_stable_id_check": {
            "document_id_count": len(legacy_acceptance_ids),
            "present_in_snapshot_count": len(legacy_acceptance_ids & stable_ids),
        },
        "test_case_stable_id_check": {
            "document_id_count": len(mapping_ids),
            "present_in_snapshot_count": len(mapping_ids & stable_ids),
        },
        "filter_assertions": filter_assertions,
        "summary": summary,
        "cases": results,
    }

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = REPORT_DIR / "report.json"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    md_path = REPORT_DIR / "README.md"
    md_path.write_text(build_markdown(report), encoding="utf-8")
    write_csv(REPORT_DIR / "pilot_id_mapping.csv", mapping_rows, [
        "old_passage_id", "stable_id", "mapping_basis", "exact_content_match", "candidate_count",
        "legal_identifier", "article", "clause", "point", "pdf_page",
    ])
    case_rows = []
    evidence_rows = []
    for case in results:
        case_rows.append({
            "case_id": case["case_id"], "case_type": case["case_type"], "question": case["question"],
            "query_context": case.get("query_context") or "", "search_query": case["search_query"],
            "category": case["category"], "tax_filter_applied": case["tax_filter_applied"],
            "tax_period": case["tax_period"], "as_of": case["as_of"],
            "candidate_count": case["candidate_count"], "matched_evidence_count": case["matched_evidence_count"],
            "required_evidence_count": case["required_evidence_count"], "recall_at_10": case["recall_at_10"],
            "median_total_ms": case["timing_summary"].get("total_ms", {}).get("median_ms"),
            "p95_total_ms": case["timing_summary"].get("total_ms", {}).get("p95_ms"),
            "top10_stable_ids": ";".join(case["retrieved_stable_ids"]),
        })
        for evidence in case["evidence_diagnostics"]:
            evidence_rows.append({
                "case_id": case["case_id"], "evidence_id": evidence["evidence_id"],
                "source_id": evidence["source_id"], "doc_code": evidence["doc_code"],
                "mapping_mode": evidence["mapping_mode"], "found_in_top10": evidence["found_in_top10"],
                "best_rank": evidence["best_rank"], "failure_family": evidence["failure_family"],
                "failure_detail": evidence["failure_detail"],
                "acceptable_stable_ids": ";".join(evidence["acceptable_stable_ids"]),
                "unmapped_old_ids": ";".join(evidence["unmapped_old_ids"]),
            })
    write_csv(REPORT_DIR / "case_results.csv", case_rows, list(case_rows[0]))
    write_csv(REPORT_DIR / "evidence_diagnostics.csv", evidence_rows, list(evidence_rows[0]))
    print(json.dumps({
        "report": str(json_path),
        "cases": len(results),
        "pilot_macro_recall_at_10": summary["pilot_macro_recall_at_10"],
        "pilot_evidence_recall_at_10": summary["pilot_evidence_recall_at_10"],
        "acceptance_evidence_recall_at_10": summary["acceptance_evidence_recall_at_10"],
        "failure_counts": failure_counts,
        "filter_assertions": f"{summary['filter_assertions_passed']}/{summary['filter_assertions_total']}",
        "median_latency_ms": summary["latency_total_ms"]["median_ms"],
        "p95_latency_ms": summary["latency_total_ms"]["p95_ms"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
