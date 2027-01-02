"""SCRUM-54: phản hồi sai cấu trúc -> (tùy chọn) thử lại có hướng dẫn sửa, rồi chặn với mã rõ ràng.

Mặc định TẮT (RESEARCH_AI_REPAIR_RETRIES=0) vì mỗi lần sửa là thêm một lần gọi model (chi phí, độ trễ).
Khi bật, tối đa 2 lần. Lời nhắc sửa lỗi KHÔNG chép lại phản hồi sai của mô hình và chỉ chứa thông điệp tĩnh
của validate_output; chỉ thử lại lỗi cấu trúc, không bao giờ thử lại lỗi hạ tầng (timeout, hạn mức, xác thực).
"""
import os
import re

from dotenv import dotenv_values

from .provider_errors import InvalidModelOutput, SafeProviderError

MAX_REPAIR_ATTEMPTS = 2
_STATIC_REASON = re.compile(r"[a-z][a-z ]{2,59}")  # thông điệp tĩnh của validate_output, vd. "citation outside allowed sources"


def repair_attempts(explicit=None):
    """Số lần sửa tối đa (0..2). Giá trị không hợp lệ -> 0 (an toàn, không tốn thêm)."""
    value = explicit if explicit is not None else {**dotenv_values(".env"), **os.environ}.get("RESEARCH_AI_REPAIR_RETRIES", "0")
    try:
        number = int(value)
    except (TypeError, ValueError):
        return 0
    return number if 0 <= number <= MAX_REPAIR_ATTEMPTS else 0


def _reason(error):
    if isinstance(error, SafeProviderError):
        return "đầu ra không phải một đối tượng JSON hợp lệ"
    text = str(error)
    return text if _STATIC_REASON.fullmatch(text) else "sai cấu trúc"


def _with_hint(messages, reason, allowed_ids):
    hint = ("\n\n[SỬA LỖI] Phản hồi trước không đạt kiểm tra tự động (" + reason + "). "
            "Trả lại đúng MỘT đối tượng JSON theo mẫu đã cho, đủ sáu phần trong sections, không thêm khóa khác, "
            "không dùng Markdown. citation_ids chỉ được lấy từ: " + ", ".join(allowed_ids) + ".")
    copy = [dict(m) for m in messages]
    if copy[-1]["role"] == "user":
        copy[-1]["content"] += hint
    else:
        copy.append({"role": "user", "content": hint.strip()})
    return copy


def generate_with_repair(complete, messages, allowed_ids, validate, *, attempts=None):
    """Gọi complete rồi validate; sai cấu trúc thì sửa tối đa `attempts` lần. Ném InvalidModelOutput khi hết lượt."""
    attempts = repair_attempts(attempts)
    reason, last = None, None
    for _ in range(attempts + 1):
        try:
            return validate(complete(_with_hint(messages, reason, allowed_ids) if reason else messages), allowed_ids)
        except SafeProviderError as error:
            if error.code != "provider_invalid_output":
                raise
            last, reason = error, _reason(error)
        except (ValueError, TypeError) as error:
            last, reason = error, _reason(error)
    if isinstance(last, SafeProviderError):
        raise last
    raise InvalidModelOutput() from None
