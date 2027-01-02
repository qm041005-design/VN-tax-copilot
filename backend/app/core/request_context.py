"""Mã request hiện tại (RFP ARC 04): middleware trong main.py đặt, _audit đọc để ghi kèm mọi dòng audit."""
from contextvars import ContextVar

current_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)
