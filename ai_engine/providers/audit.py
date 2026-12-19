"""SCRUM-54: telemetry dùng chung cho mọi provider AI (Gemini, Chat Completions/OpenAI-compatible).

Mỗi lần gọi model ghi một sự kiện gồm nhà cung cấp, mô hình, token, thời gian, kết quả và mã lỗi cố định.
Chỉ các trường trong ALLOWED_FIELDS được giữ lại: KHÔNG có prompt, phản hồi, khóa API hay dữ liệu cá nhân.
Giá (nếu có) lấy từ cấu hình môi trường; không có bảng giá mặc định vì giá thay đổi theo hợp đồng.
"""
import json
import logging
import math
import os
import re
from contextlib import contextmanager
from contextvars import ContextVar

from dotenv import dotenv_values

_AUDIT = ContextVar("provider_request_audit", default=None)
_LOG = logging.getLogger("vntax.ai.provider")

ALLOWED_FIELDS = frozenset({
    "provider", "stage", "endpoint_host", "requested_model", "model_version", "finish_reason", "result",
    "error_code", "attempts", "duration_ms", "estimated_cost", "cost_currency",
    # Chat Completions
    "prompt_tokens", "completion_tokens", "total_tokens", "reasoning_tokens", "cached_tokens",
    # Gemini
    "promptTokenCount", "candidatesTokenCount", "totalTokenCount", "thoughtsTokenCount",
})
MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}\Z")


@contextmanager
def audit_scope():
    """Gom các sự kiện gọi model trong một yêu cầu nghiên cứu (dùng trong /api/v1/research)."""
    events = []
    token = _AUDIT.set(events)
    try:
        yield events
    finally:
        _AUDIT.reset(token)


def record(event):
    clean = {k: v for k, v in event.items() if k in ALLOWED_FIELDS and v is not None}
    events = _AUDIT.get()
    if events is not None:
        events.append(clean)
    _LOG.info("ai_provider_call %s", json.dumps(clean, sort_keys=True, ensure_ascii=False))
    return clean


def _env():
    return {**dotenv_values(".env"), **os.environ}


def estimate_cost(prompt_tokens, completion_tokens):
    """Ước tính chi phí từ RESEARCH_AI_PRICE_INPUT_PER_1M / _OUTPUT_PER_1M. Trả None nếu chưa cấu hình giá."""
    if type(prompt_tokens) is not int or type(completion_tokens) is not int:
        return None
    env = _env()
    try:
        price_in = float(env.get("RESEARCH_AI_PRICE_INPUT_PER_1M", ""))
        price_out = float(env.get("RESEARCH_AI_PRICE_OUTPUT_PER_1M", ""))
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(price_in) and math.isfinite(price_out)) or price_in < 0 or price_out < 0:
        return None
    currency = str(env.get("RESEARCH_AI_PRICE_CURRENCY", "USD")).strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", currency):
        currency = "USD"
    return {"estimated_cost": round((prompt_tokens * price_in + completion_tokens * price_out) / 1_000_000, 6),
            "cost_currency": currency}


def _int(event, *names):
    for name in names:
        value = event.get(name)
        if type(value) is int and value >= 0:
            return value
    return None


def summarize_events(events):
    """Tổng hợp một yêu cầu nghiên cứu: số lần gọi, lỗi, retry, token, thời gian, chi phí ước tính."""
    summary = {"calls": len(events), "failed_calls": 0, "retries": 0, "duration_ms": 0,
               "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0,
               "estimated_cost": None, "cost_currency": None, "error_codes": []}
    for e in events:
        if e.get("error_code"):
            summary["failed_calls"] += 1
            if e["error_code"] not in summary["error_codes"]:
                summary["error_codes"].append(e["error_code"])
        attempts = e.get("attempts")
        if type(attempts) is int and attempts > 1:
            summary["retries"] += attempts - 1
        summary["duration_ms"] += _int(e, "duration_ms") or 0
        prompt = _int(e, "prompt_tokens", "promptTokenCount") or 0
        completion = _int(e, "completion_tokens", "candidatesTokenCount") or 0
        summary["prompt_tokens"] += prompt
        summary["completion_tokens"] += completion
        summary["total_tokens"] += _int(e, "total_tokens", "totalTokenCount") or (prompt + completion)
        if isinstance(e.get("estimated_cost"), (int, float)):
            summary["estimated_cost"] = round((summary["estimated_cost"] or 0) + e["estimated_cost"], 6)
            summary["cost_currency"] = e.get("cost_currency")
    return summary
