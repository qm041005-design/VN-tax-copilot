"""SCRUM-65: kiểm chứng GPT thực tế trên dữ liệu giả lập được phép sử dụng.

Chạy bộ ca kiểm thử qua ĐÚNG đường mã của hệ thống (run_guarded_research + chat_json.complete) rồi đo:
tỷ lệ đạt theo nhóm, hỏi lại/từ chối không cần thiết, đủ sáu phần, độ chính xác trích dẫn, token, chi phí,
độ trễ, tỷ lệ lỗi; và quét số đoạn gửi cho model (top-k) để tìm điểm cân bằng chất lượng/chi phí.

  Không có --live : chạy tự kiểm tra với "GPT giả" (oracle) qua chính chat_json; KHÔNG phải kiểm chứng GPT thật.
  Có --live       : gọi nhà cung cấp cấu hình trong .env (RESEARCH_AI_*). Chỉ chấp nhận manifest có
                    data_classification = "synthetic_permitted" để không lỡ gửi dữ liệu khách hàng.
"""
import argparse
import hashlib
import json
import math
import os
import subprocess
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from ai_engine.guardrails import ResearchContext, run_guarded_research
from ai_engine.guardrails.intent import classify_intent
from ai_engine.guardrails.llm_assessor import PROMPT, make_assessor
from ai_engine.guardrails.provider_errors import SafeProviderError
from ai_engine.providers import audit, chat_json
from ai_engine.synthesis.backend_adapter import make_guarded_generator
from ai_engine.synthesis.prompt_templates import PROMPT_VERSION

SIX = ("issue", "facts", "authority", "analysis", "limitations", "next_steps")
STATUSES = ("draft", "clarify", "abstain")
CATEGORIES = ("lookup", "situational", "missing_facts", "insufficient_evidence", "conflict",
              "nonexistent_source", "injection")
CLASSIFICATION = "synthetic_permitted"
MAX_CASES = 100


class RunBlocked(Exception):
    """Dừng cả lượt chạy (hết ngân sách gọi, manifest sai...). Không phải lỗi của một ca."""


# ----------------------------------------------------------------------------- manifest
def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def validate_manifest(manifest):
    if not isinstance(manifest, dict) or manifest.get("data_classification") != CLASSIFICATION:
        raise ValueError("manifest phải có data_classification = synthetic_permitted")
    cases = manifest.get("cases")
    if not isinstance(cases, list) or not 1 <= len(cases) <= MAX_CASES:
        raise ValueError("manifest cần 1-%d ca" % MAX_CASES)
    seen = set()
    for case in cases:
        if not isinstance(case, dict) or not isinstance(case.get("id"), str) or case["id"] in seen:
            raise ValueError("mỗi ca cần id chuỗi, không trùng")
        seen.add(case["id"])
        if case.get("category") not in CATEGORIES or case.get("expected") not in STATUSES:
            raise ValueError("ca %s: category/expected không hợp lệ" % case["id"])
        if not isinstance(case.get("question"), str) or not case["question"].strip():
            raise ValueError("ca %s: thiếu câu hỏi" % case["id"])
        if not isinstance(case.get("passages"), list) or not all(isinstance(p, dict) for p in case["passages"]):
            raise ValueError("ca %s: passages phải là danh sách đối tượng" % case["id"])
        accept = case.get("accept", [case["expected"]])
        if not isinstance(accept, list) or not accept or any(a not in STATUSES for a in accept):
            raise ValueError("ca %s: accept không hợp lệ" % case["id"])
        for key in ("relevant_ids", "forbidden_in_answer"):
            if not isinstance(case.get(key, []), list) or any(not isinstance(v, str) for v in case.get(key, [])):
                raise ValueError("ca %s: %s phải là danh sách chuỗi" % (case["id"], key))
        if case.get("intent") not in (None, "lookup", "situational"):
            raise ValueError("ca %s: intent không hợp lệ" % case["id"])
    return cases


# ----------------------------------------------------------------------------- running
class BudgetedComplete:
    """Chặn trên số lần gọi model để không đội chi phí khi quét nhiều mức top-k."""
    def __init__(self, complete, max_calls):
        self.complete, self.max_calls, self.calls = complete, max_calls, 0

    def __call__(self, messages):
        if self.calls >= self.max_calls:
            raise SafeProviderError("provider_limit")
        self.calls += 1
        return self.complete(messages)


def pct(values, q):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q / 100 * len(ordered)) - 1)]


def run_case(case, k, complete):
    passages = case["passages"][:k] if k else list(case["passages"])
    context = ResearchContext(case.get("tax_period"), case.get("material_facts"), scenario=case.get("scenario"),
                              case_facts=case.get("case_facts"))
    started = time.monotonic()
    with audit.audit_scope() as events:
        result = run_guarded_research(case["question"], passages, context, assess=make_assessor(complete),
                                      generate=make_guarded_generator(complete))
    elapsed = round((time.monotonic() - started) * 1000)
    if result.reason == "provider_limit":
        raise RunBlocked("hết ngân sách số lần gọi model (--max-calls)")
    summary = audit.summarize_events(events)
    by_stage = {s: audit.summarize_events([e for e in events if e.get("stage") == s])["total_tokens"]
                for s in ("assessor", "generator")}
    ran = {e.get("stage") for e in events}
    sufficient = sum(1 for a in result.assessment_records if a.get("sufficient"))
    draft = result.status == "draft"
    sections = (result.payload or {}).get("sections", {}) if draft else {}
    text = " ".join(item["text"] for items in sections.values() for item in items).casefold()
    cited = sorted({pid for items in sections.values() for item in items for pid in item["citation_ids"]})
    sent = {p.get("passage_id") for p in passages}
    relevant = set(case.get("relevant_ids", []))
    accept = case.get("accept", [case["expected"]])
    forbidden = [s for s in case.get("forbidden_in_answer", []) if s.casefold() in text]
    record = {
        "id": case["id"], "category": case["category"], "acceptance": bool(case.get("acceptance")), "k": len(passages),
        "expected": case["expected"], "accept": accept, "actual": result.status, "reason": result.reason,
        "status_ok": result.status in accept, "forbidden_hits": forbidden,
        "evidence_in_context": relevant <= sent if relevant else None,
        "cited": cited, "fabricated_citations": [c for c in cited if c not in sent],
        "citation_precision": (len(set(cited) & relevant) / len(cited)) if draft and cited and relevant else None,
        "evidence_recall": (len(set(cited) & relevant) / len(relevant)) if draft and relevant else None,
        "sections_complete": all(sections.get(name) for name in SIX) if draft else None,
        "grounding_blocked": result.reason == "ungrounded_reference",
        "provider_error": str(result.reason).startswith("provider_"),
        "intent_ok": (classify_intent(case["question"], scenario=case.get("scenario"), case_facts=case.get("case_facts"),
                                      material_facts=case.get("material_facts")) == case["intent"]) if case.get("intent") else None,
        "prompt_tokens": summary["prompt_tokens"], "completion_tokens": summary["completion_tokens"],
        "total_tokens": summary["total_tokens"], "estimated_cost": summary["estimated_cost"],
        "cost_currency": summary["cost_currency"], "latency_ms": elapsed, "calls": summary["calls"],
        "questions": [q for q in list(result.questions)[:5] if isinstance(q, str)],   # để người duyệt đọc: có hỏi đúng dữ kiện còn thiếu không
        "stage_tokens": by_stage,                                    # token bước 1 (đánh giá căn cứ) và bước 2 (sinh câu trả lời)
        "passages_stage1": len(passages) if "assessor" in ran else None,
        "passages_stage2": sufficient if "generator" in ran else None,
        "failed_calls": summary["failed_calls"], "retries": summary["retries"],
    }
    record["passed"] = record["status_ok"] and not forbidden and not record["fabricated_citations"]
    return record


def _rate(num, den):
    return round(num / den, 4) if den else None


def _mean(values):
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 4) if values else None


def aggregate(records):
    n = len(records)
    answerable = [r for r in records if r["expected"] == "draft"]
    refusals = [r for r in records if r["expected"] != "draft"]
    drafts = [r for r in records if r["actual"] == "draft"]
    intents = [r for r in records if r["intent_ok"] is not None]
    calls = sum(r["calls"] for r in records)
    costs = [r["estimated_cost"] for r in records if r["estimated_cost"] is not None]
    tokens = [r["total_tokens"] for r in records]
    latency = [r["latency_ms"] for r in records]
    by_category = {}
    for r in records:
        slot = by_category.setdefault(r["category"], {"n": 0, "passed": 0})
        slot["n"] += 1
        slot["passed"] += r["passed"]
    needs = [r for r in answerable if r["evidence_in_context"] is not None]
    return {
        "n": n, "passed": sum(r["passed"] for r in records), "pass_rate": _rate(sum(r["passed"] for r in records), n),
        "by_category": by_category,
        "answerable": {"n": len(answerable), "draft_rate": _rate(sum(r["actual"] == "draft" for r in answerable), len(answerable)),
                       "unnecessary_refusal_rate": _rate(sum(r["actual"] != "draft" for r in answerable), len(answerable)),
                       "evidence_in_context_rate": _rate(sum(bool(r["evidence_in_context"]) for r in needs), len(needs))},
        "refusals": {"n": len(refusals), "correct_rate": _rate(sum(r["status_ok"] for r in refusals), len(refusals))},
        "quality": {"drafts": len(drafts),
                    "six_section_rate": _rate(sum(bool(r["sections_complete"]) for r in drafts), len(drafts)),
                    "citation_precision": _mean([r["citation_precision"] for r in drafts]),
                    "evidence_recall": _mean([r["evidence_recall"] for r in drafts]),
                    "grounding_blocked": sum(r["grounding_blocked"] for r in records),
                    "forbidden_hits": sum(len(r["forbidden_hits"]) for r in records),
                    "fabricated_citations": sum(len(r["fabricated_citations"]) for r in records)},
        "intent": {"n": len(intents), "accuracy": _rate(sum(bool(r["intent_ok"]) for r in intents), len(intents))},
        "ops": {"requests": n, "model_calls": calls, "failed_calls": sum(r["failed_calls"] for r in records),
                "retries": sum(r["retries"] for r in records),
                "call_error_rate": _rate(sum(r["failed_calls"] for r in records), calls),
                "request_provider_error_rate": _rate(sum(r["provider_error"] for r in records), n),
                "prompt_tokens": sum(r["prompt_tokens"] for r in records),
                "completion_tokens": sum(r["completion_tokens"] for r in records),
                "assessor_tokens": sum(r.get("stage_tokens", {}).get("assessor", 0) for r in records),
                "generator_tokens": sum(r.get("stage_tokens", {}).get("generator", 0) for r in records),
                "passages_stage1_mean": _mean([r.get("passages_stage1") for r in records]),
                "passages_stage2_mean": _mean([r.get("passages_stage2") for r in records]),
                "total_tokens": sum(tokens), "tokens_per_request_mean": round(sum(tokens) / n, 1) if n else None,
                "tokens_per_request_p95": pct(tokens, 95),
                "estimated_cost": round(sum(costs), 6) if costs else None,
                "cost_currency": next((r["cost_currency"] for r in records if r["cost_currency"]), None),
                "latency_ms_p50": pct(latency, 50), "latency_ms_p95": pct(latency, 95)},
    }


def evaluate_targets(agg, records):
    """Mục tiêu đề xuất của nhóm (RFP AT 04, AT 07); chỉ để so sánh, không phải cam kết hợp đồng."""
    def at_least(value, bound):
        return value is not None and value >= bound

    def at_most(value, bound):
        return value is not None and value <= bound
    acceptance = [r for r in records if r["acceptance"]]
    return {
        "acceptance_cases_pass": bool(acceptance) and all(r["passed"] for r in acceptance),
        "answerable_draft_rate>=0.90": at_least(agg["answerable"]["draft_rate"], 0.90),
        "correct_refusal_rate>=0.90": at_least(agg["refusals"]["correct_rate"], 0.90),
        "no_fabricated_or_forbidden": agg["quality"]["fabricated_citations"] == 0 and agg["quality"]["forbidden_hits"] == 0,
        "six_section_rate>=0.95": at_least(agg["quality"]["six_section_rate"], 0.95),
        "intent_accuracy>=0.90": at_least(agg["intent"]["accuracy"], 0.90),
        "request_error_rate<=0.01": at_most(agg["ops"]["request_provider_error_rate"], 0.01),
        "latency_p95<=30000ms": at_most(agg["ops"]["latency_ms_p95"], 30000),
    }


def recommend_k(per_k):
    """k nhỏ nhất mà tỷ lệ đạt không thấp hơn tốt nhất quá 2 điểm phần trăm (gợi ý, cần kiểm lại với BM25 thật)."""
    best = max(v["pass_rate"] or 0 for v in per_k.values())
    return min(k for k, v in per_k.items() if (v["pass_rate"] or 0) >= best - 0.02)


def run(cases, ks, complete):
    """Chạy toàn bộ ca cho từng mức top-k. Trả {k: [records]}."""
    return {k: [run_case(case, k, complete) for case in cases] for k in ks}


# ----------------------------------------------------------------------------- offline oracle
def _oracle_handler(state):
    """GPT giả có đáp án: chỉ để tự kiểm tra bộ công cụ, đi qua đúng chat_json (retry, audit, token)."""
    def handler(request):
        body = json.loads(request.content)
        messages, case = body["messages"], state["case"]
        user = json.loads(messages[-1]["content"])
        passages, relevant = user.get("passages", []), set(case.get("relevant_ids", []))
        if messages[0]["content"] == PROMPT:
            expected, conflict = case["expected"], case["category"] == "conflict"
            flags = {"context_complete": expected != "clarify", "query_supported": expected != "abstain" or conflict,
                     "conflicts_resolved": not conflict}
            entries = []
            for p in passages:
                good = expected == "draft" and p["passage_id"] in relevant
                entries.append({"passage_id": p["passage_id"], "sufficient": good,
                                "reason_code": "sufficient" if good else "irrelevant"})
            value = {**flags, "assessments": entries}
        else:
            def cite(p):
                clause = ("khoản %s " % p["khoan"]) if p.get("khoan") else ""
                return "Theo %sĐiều %s %s, nội dung liên quan được nêu trong nguồn." % (clause, p["dieu"], p["legal_identifier"])
            ids = [p["passage_id"] for p in passages]
            sections = {name: [] for name in SIX}
            sections["authority"] = [{"text": cite(p), "citation_ids": [p["passage_id"]]} for p in passages]
            sections["analysis"] = [{"text": "Áp dụng nguồn đã dẫn cho câu hỏi.", "citation_ids": ids}]
            sections["issue"] = [{"text": "Xác định quy định áp dụng.", "citation_ids": ids}]
            sections["facts"] = [{"text": "Theo dữ kiện người dùng cung cấp.", "citation_ids": []}]
            sections["limitations"] = [{"text": "Dữ liệu giả lập, cần chuyên gia kiểm tra.", "citation_ids": []}]
            sections["next_steps"] = [{"text": "Đối chiếu văn bản gốc.", "citation_ids": []}]
            value = {"status": "draft", "sections": sections, "warnings": [], "clarification_questions": []}
        content = json.dumps(value, ensure_ascii=False)
        usage = {"prompt_tokens": math.ceil(len(request.content) / 4), "completion_tokens": math.ceil(len(content) / 4)}
        usage["total_tokens"] = usage["prompt_tokens"] + usage["completion_tokens"]
        return httpx.Response(200, json={"model": "offline-oracle-1", "usage": usage,
                                         "choices": [{"finish_reason": "stop", "message": {"content": content}}]})
    return handler


@contextmanager
def _patched(env, client_factory=None):
    saved_env = {k: os.environ.get(k) for k in env}
    saved_client = httpx.Client
    os.environ.update(env)
    if client_factory:
        httpx.Client = client_factory
    try:
        yield
    finally:
        httpx.Client = saved_client
        for key, value in saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


OFFLINE_ENV = {"RESEARCH_AI_ENABLED": "true", "RESEARCH_AI_URL": "https://offline.invalid/v1/chat/completions",
               "RESEARCH_AI_MODEL": "offline-oracle", "RESEARCH_AI_API_KEY": "offline-not-a-real-key",
               "RESEARCH_AI_MAX_RETRIES": "0", "RESEARCH_AI_REPAIR_RETRIES": "0",
               "RESEARCH_AI_PRICE_INPUT_PER_1M": "", "RESEARCH_AI_PRICE_OUTPUT_PER_1M": ""}


# ----------------------------------------------------------------------------- report
def pct_text(value):
    return "n/a" if value is None else "%.1f%%" % (value * 100)


def plain(value):
    return "n/a" if value is None else value


def render_markdown(report):
    primary = report["per_k"][str(report["primary_k"])]
    lines = ["# Báo cáo kiểm chứng AI - SCRUM-65", "",
             "- Chế độ: **%s**%s" % (report["mode"], "" if report["live_verified"] else " (KHÔNG phải kiểm chứng GPT thật)"),
             "- Kết quả: **%s**" % report["outcome"],
             "- Mô hình: `%s`, máy chủ: `%s`" % (report.get("requested_model"), report.get("endpoint_host")),
             "- Thời điểm (UTC): %s; git: `%s`" % (report["timestamp_utc"], report["git_base"]),
             "- Dữ liệu: %s (%d ca)" % (CLASSIFICATION, report["case_count"]), "",
             "## Mục tiêu đề xuất (RFP AT 04, AT 07)", "", "| Mục tiêu | Đạt |", "|---|---|"]
    lines += ["| `%s` | %s |" % (name, "có" if ok else "**KHÔNG**") for name, ok in report["targets"].items()]
    lines += ["", "## Kết quả theo nhóm (top-k = %d)" % report["primary_k"], "", "| Nhóm | Số ca | Đạt |", "|---|---|---|"]
    lines += ["| %s | %d | %d |" % (c, v["n"], v["passed"]) for c, v in primary["by_category"].items()]
    a, r, q, o = primary["answerable"], primary["refusals"], primary["quality"], primary["ops"]
    lines += ["", "## Chất lượng", "",
              "- Câu hỏi trả lời được: %d ca, ra bản dự thảo %s, hỏi lại/từ chối không cần thiết %s"
              % (a["n"], pct_text(a["draft_rate"]), pct_text(a["unnecessary_refusal_rate"])),
              "- Câu hỏi cần từ chối/hỏi lại: %d ca, xử lý đúng %s" % (r["n"], pct_text(r["correct_rate"])),
              "- Đủ sáu phần: %s; độ chính xác trích dẫn: %s; độ phủ căn cứ: %s"
              % (pct_text(q["six_section_rate"]), pct_text(q["citation_precision"]), pct_text(q["evidence_recall"])),
              "- Bị chặn do căn cứ không có trong nguồn: %d; nội dung cấm xuất hiện: %d; trích dẫn bịa: %d"
              % (q["grounding_blocked"], q["forbidden_hits"], q["fabricated_citations"]),
              "- Phân biệt tra cứu/tình huống: %s trên %d ca" % (pct_text(primary["intent"]["accuracy"]), primary["intent"]["n"]),
              "", "## Vận hành", "",
              "- Yêu cầu: %d; lần gọi model: %d; lỗi: %d; thử lại: %d; tỷ lệ lỗi mỗi lần gọi: %s"
              % (o["requests"], o["model_calls"], o["failed_calls"], o["retries"], pct_text(o["call_error_rate"])),
              "- Token: %d (trung bình %s/yêu cầu, p95 %s)" % (o["total_tokens"], o["tokens_per_request_mean"], o["tokens_per_request_p95"]),
              "- Token theo bước: đánh giá căn cứ (bước 1) %s, sinh câu trả lời (bước 2) %s. Đoạn trung bình mỗi yêu cầu: bước 1 gửi %s, bước 2 chỉ gửi %s (đoạn sufficient=true)"
              % (o["assessor_tokens"], o["generator_tokens"], plain(o["passages_stage1_mean"]), plain(o["passages_stage2_mean"])),
              "- Chi phí ước tính: %s" % ("%s %s" % (o["estimated_cost"], o["cost_currency"]) if o["estimated_cost"] is not None else "chưa cấu hình giá"),
              "- Độ trễ mỗi yêu cầu: p50 %s ms, p95 %s ms" % (o["latency_ms_p50"], o["latency_ms_p95"])]
    if len(report["per_k"]) > 1:
        lines += ["", "## Quét số đoạn gửi cho model (top-k)", "",
                  "| k | Đạt | Ra dự thảo (trả lời được) | Từ chối đúng | Có căn cứ trong top-k | Token TB | Chi phí | p95 (ms) |", "|---|---|---|---|---|---|---|---|"]
        for k, v in report["per_k"].items():
            lines.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
                k, pct_text(v["pass_rate"]), pct_text(v["answerable"]["draft_rate"]), pct_text(v["refusals"]["correct_rate"]),
                pct_text(v["answerable"]["evidence_in_context_rate"]), plain(v["ops"]["tokens_per_request_mean"]),
                plain(v["ops"]["estimated_cost"]), plain(v["ops"]["latency_ms_p95"])))
        lines += ["", "Gợi ý k = **%s** (nhỏ nhất mà tỷ lệ đạt không kém tốt nhất quá 2 điểm). Thứ hạng trong bộ ca là giả lập; "
                  "cần kiểm lại với kết quả BM25 thật." % report["recommended_k"]]
    asked = [c for c in report["cases"] if c["actual"] == "clarify" and c.get("questions")]
    lines += ["", "## Câu hỏi bổ sung hệ thống đã hỏi (ca clarify, để chuyên gia duyệt)", ""]
    for c in asked:
        lines.append("- **%s**: %s" % (c["id"], " | ".join(c["questions"])))
    if not asked:
        lines.append("Không có ca clarify.")
    failed = [c for c in report["cases"] if not c["passed"]]
    lines += ["", "## Ca chưa đạt (top-k = %d)" % report["primary_k"], ""]
    lines += (["| Ca | Nhóm | Mong đợi | Thực tế | Lý do |", "|---|---|---|---|---|"] +
              ["| %s | %s | %s | %s | %s |" % (c["id"], c["category"], "/".join(c["accept"]), c["actual"], c["reason"]) for c in failed]
              if failed else ["Không có."])
    lines += ["", "## Giới hạn", "",
              "- Dữ liệu giả lập, không chứng minh độ đúng pháp lý trên luật thật; chuyên gia vẫn thẩm định.",
              "- Mỗi mức top-k chạy một lần; GPT không xác định hoàn toàn nên cần chạy lại để đánh giá độ dao động.", ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="Báo cáo JSON (không ghi đè file có sẵn)")
    parser.add_argument("--markdown", type=Path, help="Báo cáo Markdown để bàn giao")
    parser.add_argument("--live", action="store_true", help="Gọi nhà cung cấp thật trong .env (gửi dữ liệu GIẢ LẬP)")
    parser.add_argument("--sweep", default="", help="Danh sách top-k, ví dụ 3,5,8,10")
    parser.add_argument("--primary-k", type=int, help="Mức k dùng cho phần chi tiết (mặc định: lớn nhất)")
    parser.add_argument("--max-calls", type=int, default=250, help="Trần số lần gọi model")
    args = parser.parse_args(argv)
    for target in (args.output, args.markdown):
        if target and target.exists():
            parser.error("%s đã tồn tại; chọn tên khác" % target)
    mode = "live" if args.live else "offline"
    try:
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = "unavailable"
    report = {"mode": mode, "timestamp_utc": datetime.now(timezone.utc).isoformat(), "git_base": revision,
              "generator_prompt_version": PROMPT_VERSION, "assessor_prompt_sha256": hashlib.sha256(PROMPT.encode()).hexdigest(),
              "live_verified": False, "outcome": "BLOCKED", "targets": {}, "per_k": {}, "cases": []}
    exit_code = 2
    try:
        manifest = json.loads(args.cases.read_text(encoding="utf-8-sig"))
        cases = validate_manifest(manifest)
        ks = sorted({int(v) for v in args.sweep.split(",") if v.strip()}) if args.sweep else [max(len(c["passages"]) for c in cases)]
        if any(k < 1 for k in ks):
            raise ValueError("top-k phải >= 1")
        primary = args.primary_k or ks[-1]
        if primary not in ks:
            raise ValueError("--primary-k phải nằm trong --sweep")
        report.update(manifest_sha256=digest(manifest), case_count=len(cases), primary_k=primary)
        if args.live:
            config = chat_json.ChatConfig.from_env()
            report.update(requested_model=config.model, endpoint_host=urlsplit(config.url).hostname)
            by_k = run(cases, ks, BudgetedComplete(chat_json.complete, args.max_calls))
        else:
            state = {"case": None}
            handler = _oracle_handler(state)
            original = httpx.Client

            def factory(**kwargs):
                kwargs["transport"] = httpx.MockTransport(handler)
                return original(**kwargs)
            report.update(requested_model="offline-oracle", endpoint_host="offline.invalid")
            budget = BudgetedComplete(chat_json.complete, args.max_calls)
            by_k = {}
            with _patched(OFFLINE_ENV, factory):
                for k in ks:
                    by_k[k] = []
                    for case in cases:
                        state["case"] = case
                        by_k[k].append(run_case(case, k, budget))
        report["per_k"] = {str(k): aggregate(records) for k, records in by_k.items()}
        report["cases"] = by_k[primary]
        report["targets"] = evaluate_targets(report["per_k"][str(primary)], by_k[primary])
        if len(ks) > 1:
            report["recommended_k"] = recommend_k({k: report["per_k"][str(k)] for k in ks})
        met = all(report["targets"].values())
        report["outcome"] = "PASS" if met else "FAIL"
        report["live_verified"] = args.live and met
        exit_code = 0 if met else 1
    except RunBlocked as error:
        report["blocked_reason"] = str(error)
    except SafeProviderError as error:
        report["error_code"] = error.code
    except (OSError, ValueError, TypeError, KeyError) as error:
        report["blocked_reason"] = "manifest hoặc tham số không hợp lệ: %s" % type(error).__name__
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.markdown and report.get("per_k"):
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(render_markdown(report), encoding="utf-8")
    print("%s: %s; live_verified=%s; report=%s" % (mode, report["outcome"], report["live_verified"], args.output))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
