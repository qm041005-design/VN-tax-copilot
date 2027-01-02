"""SCRUM-54: thử lại có giới hạn cho lỗi tạm thời của provider (429, 5xx, lỗi mạng).

Chỉ thử lại khi SafeProviderError.retryable; số lần, độ trễ và tổng thời gian đều bị chặn trên để
không làm hỏng mục tiêu độ trễ (AT 07) hay đội chi phí. Không bao giờ chuyển sang nhà cung cấp khác (ARC 08).
"""
import time

from ai_engine.guardrails.provider_errors import SafeProviderError

DEFAULT_CAP_SECONDS = 5.0       # chờ tối đa giữa hai lần
DEFAULT_BUDGET_SECONDS = 15.0   # không thử lại nếu đã tốn + chờ quá ngưỡng này


def call_with_retries(fn, *, max_retries, backoff, cap=DEFAULT_CAP_SECONDS, budget=DEFAULT_BUDGET_SECONDS,
                      sleep=None, clock=None):
    """Trả (kết quả, số lần gọi). Khi thất bại, ném SafeProviderError cuối kèm .attempts."""
    sleep = sleep or time.sleep
    clock = clock or time.monotonic
    started = clock()
    attempts = 0
    while True:
        attempts += 1
        try:
            return fn(), attempts
        except SafeProviderError as error:
            error.attempts = attempts
            if not error.retryable or attempts > max_retries:
                raise
            delay = error.retry_after if error.retry_after is not None else backoff * 2 ** (attempts - 1)
            delay = min(max(delay, 0.0), cap)
            if clock() - started + delay > budget:
                raise
            sleep(delay)
