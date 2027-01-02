"""SCRUM-68/65: so sánh token THỰC của luồng GPT (SCRUM-54) giữa các chế độ lấy đoạn: Top-10 và adaptive.

Chạy cùng bộ câu hỏi qua POST /api/v1/research ở từng chế độ, đọc token thực từ audit (provider_summary,
provider_events) và so với số liệu Thanh đo (evaluation/reports/scrum68/token_evaluation.json).

  adaptive : bỏ trống `limit` (nhánh scrum-68 mặc định là adaptive)     top10 : "limit": 10     top5 : "limit": 5

Lưu ý: chạy trong tiến trình hiện tại với cơ sở dữ liệu đã cấu hình (DATABASE_URL), tạo 1 hồ sơ vụ việc và các dòng lịch sử
tra cứu thử; dùng DB demo/dev, không dùng DB thật của khách. Token xác thực lấy từ biến môi trường COMPARE_BEARER_TOKEN
(không nhận qua tham số để khỏi lọt vào lịch sử lệnh). Cấu hình GPT đặt bằng biến môi trường RESEARCH_AI_* như SCRUM-54.
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODES = {"adaptive": None, "top10": 10}
KNOWN_MODES = {"adaptive": None, "top5": 5, "top10": 10}


class BudgetExceeded(Exception):
    pass


def saving(candidate, baseline):
    """Tỷ lệ tiết kiệm (%) của candidate so với baseline."""
    return round((baseline - candidate) / baseline * 100, 2) if baseline else None


def audit_detail(session_factory, history_id):
    from app.models import AuditLog  # nhập muộn: cần sys.path của backend
    with session_factory() as db:
        row = db.query(AuditLog).filter_by(action="research.guardrail", resource_id=history_id).first()
        return dict(row.detail) if row else {}


def cited_ids(research_result):
    sections = (research_result or {}).get("sections") or {}
    return sorted({pid for items in sections.values() if isinstance(items, list)
                   for item in items if isinstance(item, dict) for pid in item.get("citation_ids", [])})


def stage_numbers(events):
    from ai_engine.providers import audit
    out = {}
    for stage in ("assessor", "generator"):
        selected = [e for e in events if e.get("stage") == stage]
        s = audit.summarize_events(selected)
        out[stage] = {"calls": s["calls"], "prompt_tokens": s["prompt_tokens"], "completion_tokens": s["completion_tokens"],
                      "cached_tokens": sum(e["cached_tokens"] for e in selected if type(e.get("cached_tokens")) is int),
                      "duration_ms": s["duration_ms"]}
    return out


def run_one(client, headers, session_factory, matter_id, case, limit):
    body = {"matter_id": matter_id, "question": case["question"]}
    if case.get("material_facts"):
        body["material_facts"] = case["material_facts"]
    if limit is not None:
        body["limit"] = limit
    response = client.post("/api/v1/research", headers=headers, json=body)
    if response.status_code != 201:
        return {"case_id": case["id"], "http_status": response.status_code, "error": True}
    data = response.json()
    detail = audit_detail(session_factory, data["history"]["id"])
    events, summary = detail.get("provider_events", []), detail.get("provider_summary", {})
    stages = stage_numbers(events)
    result = data.get("research_result") or {}
    return {
        "case_id": case["id"], "http_status": 201, "error": False, "status": result.get("status"), "reason": detail.get("reason"),
        "passages_retrieved": len(data.get("sources", [])),
        "passages_sufficient": sum(1 for a in detail.get("assessment_records", []) if a.get("sufficient")),
        "stage1_prompt": stages["assessor"]["prompt_tokens"], "stage2_prompt": stages["generator"]["prompt_tokens"],
        "stage1_completion": stages["assessor"]["completion_tokens"], "stage2_completion": stages["generator"]["completion_tokens"],
        "cached_tokens": stages["assessor"]["cached_tokens"] + stages["generator"]["cached_tokens"],
        "combined_prompt": stages["assessor"]["prompt_tokens"] + stages["generator"]["prompt_tokens"],
        "combined_completion": stages["assessor"]["completion_tokens"] + stages["generator"]["completion_tokens"],
        "total_tokens": summary.get("total_tokens", 0), "estimated_cost": summary.get("estimated_cost"),
        "provider_ms": summary.get("duration_ms", 0), "calls": summary.get("calls", 0),
        "failed_calls": summary.get("failed_calls", 0), "retries": summary.get("retries", 0),
        "cited": cited_ids(result),
    }


def run_comparison(client, headers, session_factory, cases, modes, max_requests=60):
    matters, rows = {}, []
    for case in cases:
        period = case.get("tax_period") or "2026"
        if period not in matters:
            r = client.post("/api/v1/matters", headers=headers, json={
                "title": "SCRUM-68 so sanh token (xoa duoc) %s" % period, "client_name": "SCRUM-68", "tax_period": period})
            if r.status_code != 201:
                raise RuntimeError("không tạo được hồ sơ thử (HTTP %s); kiểm tra token và quyền ghi" % r.status_code)
            matters[period] = r.json()["id"]
        for mode, limit in modes.items():
            if len(rows) >= max_requests:
                raise BudgetExceeded("vượt --max-requests=%d" % max_requests)
            rows.append({"mode": mode, "limit": limit, **run_one(client, headers, session_factory, matters[period], case, limit)})
    return rows


def summarize(rows, baseline="top10", candidate="adaptive"):
    by_case = {}
    for r in rows:
        by_case.setdefault(r["case_id"], {})[r["mode"]] = r
    pairs, comparisons = [], []
    for case_id, modes in by_case.items():
        a, b = modes.get(candidate), modes.get(baseline)
        if not a or not b or a["error"] or b["error"]:
            continue
        pairs.append((a, b))
        comparisons.append({"case_id": case_id, "status_same": a["status"] == b["status"],
                            "evidence_lost": sorted(set(b["cited"]) - set(a["cited"])),
                            "stage1_saving_pct": saving(a["stage1_prompt"], b["stage1_prompt"]),
                            "combined_saving_pct": saving(a["combined_prompt"], b["combined_prompt"]),
                            "passages": (a["passages_retrieved"], b["passages_retrieved"])})

    def total(key, side):
        return sum(p[side][key] for p in pairs)
    return {
        "baseline": baseline, "candidate": candidate, "paired_cases": len(pairs), "per_case": comparisons,
        "stage1_prompt": {candidate: total("stage1_prompt", 0), baseline: total("stage1_prompt", 1),
                          "saving_pct": saving(total("stage1_prompt", 0), total("stage1_prompt", 1))},
        "combined_prompt": {candidate: total("combined_prompt", 0), baseline: total("combined_prompt", 1),
                            "saving_pct": saving(total("combined_prompt", 0), total("combined_prompt", 1))},
        "total_tokens": {candidate: total("total_tokens", 0), baseline: total("total_tokens", 1),
                         "saving_pct": saving(total("total_tokens", 0), total("total_tokens", 1))},
        "provider_ms": {candidate: total("provider_ms", 0), baseline: total("provider_ms", 1)},
        "rows_without_model_calls": sum(1 for r in rows if not r["error"] and r["calls"] == 0),
        "status_agreement": sum(c["status_same"] for c in comparisons),
        "cases_with_evidence_lost": sum(bool(c["evidence_lost"]) for c in comparisons),
    }


def compare_with_reference(rows, reference):
    """So số đo lại với live_gpt_sample_3_cases của Thanh theo (case_id, mode)."""
    runs = {(r["case_id"], r["mode"]): r for r in (reference.get("live_gpt_sample_3_cases") or {}).get("runs", [])}
    out = []
    for r in rows:
        ref = runs.get((r["case_id"], r["mode"]))
        if not ref or r["error"]:
            continue
        item = {"case_id": r["case_id"], "mode": r["mode"]}
        for label, mine, theirs in (("stage1_prompt", r["stage1_prompt"], (ref.get("stage1_assessor") or {}).get("prompt_tokens")),
                                    ("stage2_prompt", r["stage2_prompt"], (ref.get("stage2_synthesis") or {}).get("prompt_tokens")),
                                    ("combined_prompt", r["combined_prompt"], ref.get("combined_prompt_tokens"))):
            item[label] = {"measured": mine, "thanh": theirs,
                           "diff_pct": round((mine - theirs) / theirs * 100, 2) if isinstance(theirs, int) and theirs else None}
        out.append(item)
    return out


def render(rows, summary, reference_rows):
    s1, cb = summary["stage1_prompt"], summary["combined_prompt"]
    lines = ["# So sánh token thực: %s so với %s" % (summary["candidate"], summary["baseline"]), "",
             "- Số ca ghép cặp: %d; cùng trạng thái: %d; ca mất căn cứ so với %s: %d"
             % (summary["paired_cases"], summary["status_agreement"], summary["baseline"], summary["cases_with_evidence_lost"]),
             "- Dòng KHÔNG gọi model lần nào: %d (nếu khác 0: ca bị hỏi lại/từ chối trước khi gọi, hoặc GPT chưa được cấu hình)" % summary["rows_without_model_calls"],
             "- Input bước 1 (đánh giá căn cứ): %s -> %s, tiết kiệm %s%%" % (s1[summary["baseline"]], s1[summary["candidate"]], s1["saving_pct"]),
             "- Input cả hai bước: %s -> %s, tiết kiệm %s%%" % (cb[summary["baseline"]], cb[summary["candidate"]], cb["saving_pct"]),
             "- Tổng token: tiết kiệm %s%%" % summary["total_tokens"]["saving_pct"], "",
             "| Ca | Chế độ | Trạng thái | Đoạn tìm/đủ căn cứ | B1 input | B2 input | Cả hai | Trích dẫn |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["error"]:
            lines.append("| %s | %s | LỖI HTTP %s | | | | | |" % (r["case_id"], r["mode"], r["http_status"]))
        else:
            lines.append("| %s | %s | %s | %s/%s | %s | %s | %s | %s |" % (r["case_id"], r["mode"], r["status"], r["passages_retrieved"],
                         r["passages_sufficient"], r["stage1_prompt"], r["stage2_prompt"], r["combined_prompt"], len(r["cited"])))
    lost = [c for c in summary["per_case"] if c["evidence_lost"] or not c["status_same"]]
    lines += ["", "## Ca khác trạng thái hoặc mất căn cứ", ""]
    lines += ["- %s: cùng trạng thái=%s, căn cứ bị mất=%s" % (c["case_id"], c["status_same"], c["evidence_lost"]) for c in lost] or ["Không có."]
    if reference_rows:
        lines += ["", "## Đối chiếu với số liệu của Thanh (live_gpt_sample_3_cases)", "",
                  "| Ca | Chế độ | B1 đo lại/Thanh | B2 đo lại/Thanh | Cả hai đo lại/Thanh | Lệch cả hai |", "|---|---|---|---|---|---|"]
        for x in reference_rows:
            lines.append("| %s | %s | %s/%s | %s/%s | %s/%s | %s%% |" % (x["case_id"], x["mode"], x["stage1_prompt"]["measured"], x["stage1_prompt"]["thanh"],
                         x["stage2_prompt"]["measured"], x["stage2_prompt"]["thanh"], x["combined_prompt"]["measured"],
                         x["combined_prompt"]["thanh"], x["combined_prompt"]["diff_pct"]))
    lines += ["", "## Giới hạn", "",
              "- Token đo lại lấy từ nhà cung cấp qua luồng SCRUM-54; số của Thanh cho 27 ca là ước lượng đầu vào, nên so riêng từng loại.",
              "- Mỗi chế độ chạy một lần; GPT không xác định hoàn toàn nên cần chạy lại để xem độ dao động.", ""]
    return "\n".join(lines)


def load_cases(path):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    cases = data["cases"] if isinstance(data, dict) else data
    for c in cases:
        if not (isinstance(c, dict) and isinstance(c.get("id"), str) and isinstance(c.get("question"), str) and c["question"].strip()):
            raise ValueError("mỗi ca cần id và question")
    return cases


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cases", required=True, help="JSON: danh sách {id, question, tax_period?, material_facts?}")
    parser.add_argument("--modes", default="adaptive,top10", help="Trong: adaptive, top5, top10")
    parser.add_argument("--reference", help="token_evaluation.json của Thanh (để đối chiếu)")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--markdown", type=Path)
    parser.add_argument("--max-requests", type=int, default=60, help="Trần số yêu cầu (mỗi yêu cầu ~2 lần gọi GPT)")
    args = parser.parse_args(argv)
    for target in (args.output, args.markdown):
        if target and target.exists():
            parser.error("%s đã tồn tại; chọn tên khác" % target)
    names = [m.strip() for m in args.modes.split(",") if m.strip()]
    if not names or any(m not in KNOWN_MODES for m in names):
        parser.error("--modes chỉ nhận: %s" % ", ".join(KNOWN_MODES))
    token = os.environ.get("COMPARE_BEARER_TOKEN", "")
    if not token:
        parser.error("đặt biến môi trường COMPARE_BEARER_TOKEN (token của một người dùng có quyền ghi hồ sơ)")
    sys.path[:0] = [str(ROOT), str(ROOT / "backend")]
    from fastapi.testclient import TestClient
    from app.core.database import SessionLocal
    from app.main import app
    cases = load_cases(args.cases)
    modes = {m: KNOWN_MODES[m] for m in names}
    rows = run_comparison(TestClient(app), {"Authorization": "Bearer " + token}, SessionLocal, cases, modes, args.max_requests)
    candidate, baseline = ("adaptive", "top10") if {"adaptive", "top10"} <= set(names) else (names[0], names[-1])
    summary = summarize(rows, baseline=baseline, candidate=candidate)
    reference_rows = []
    if args.reference:
        reference_rows = compare_with_reference(rows, json.loads(Path(args.reference).read_text(encoding="utf-8-sig")))
    report = {"modes": modes, "rows": rows, "summary": summary, "reference_comparison": reference_rows}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.markdown:
        args.markdown.write_text(render(rows, summary, reference_rows), encoding="utf-8")
    print("xong: %d yêu cầu; tiết kiệm input bước 1: %s%%, cả hai bước: %s%%; báo cáo: %s" % (
        len(rows), summary["stage1_prompt"]["saving_pct"], summary["combined_prompt"]["saving_pct"], args.output))
    if rows and all(r["error"] or r["calls"] == 0 for r in rows):
        print("CẢNH BÁO: không có lần gọi model nào. Kiểm tra RESEARCH_ASSESSOR, RESEARCH_COMPLETION, RESEARCH_AI_ENABLED, khóa API; "
              "số liệu tiết kiệm KHÔNG có giá trị.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
