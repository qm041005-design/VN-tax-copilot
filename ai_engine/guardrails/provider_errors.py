"""Fixed public error codes; never carry upstream exception text or response."""
import math

CODES = frozenset({"provider_disabled", "provider_configuration", "provider_timeout", "provider_auth",
                   "provider_rate_limit", "provider_quota", "provider_http", "provider_network",
                   "provider_invalid_output", "provider_limit"})
# Mặc định chỉ thử lại lỗi tạm thời ngắn. Timeout KHÔNG thử lại (tránh nhân đôi độ trễ p95); 5xx do nơi gọi đánh dấu.
RETRYABLE_BY_DEFAULT = frozenset({"provider_rate_limit", "provider_network"})

DEFAULT_MESSAGE = "Dịch vụ AI chưa hoàn tất xử lý an toàn; vui lòng thử lại hoặc liên hệ quản trị."
PUBLIC_MESSAGES = {
    "provider_quota": "Hạn mức sử dụng dịch vụ AI đã hết; vui lòng liên hệ quản trị viên.",
    "provider_rate_limit": "Dịch vụ AI đang quá tải; vui lòng thử lại sau ít phút.",
    "provider_timeout": "Dịch vụ AI phản hồi quá chậm; vui lòng thử lại.",
    "provider_network": "Không kết nối được dịch vụ AI; vui lòng thử lại sau.",
    "provider_http": "Dịch vụ AI tạm thời gặp lỗi; vui lòng thử lại sau.",
    "provider_auth": "Dịch vụ AI chưa được cấu hình đúng; vui lòng liên hệ quản trị viên.",
    "provider_configuration": "Dịch vụ AI chưa được cấu hình đúng; vui lòng liên hệ quản trị viên.",
    "provider_disabled": "Dịch vụ AI đang tắt; chỉ tìm kiếm nguồn khả dụng.",
    "provider_invalid_output": "Dịch vụ AI trả về dữ liệu không hợp lệ nên đã bị chặn; vui lòng thử lại.",
}


def public_message(code):
    """Thông báo tiếng Việt cố định theo mã lỗi; không bao giờ chứa nội dung từ nhà cung cấp."""
    return PUBLIC_MESSAGES.get(code, DEFAULT_MESSAGE)


class InvalidModelOutput(ValueError):
    """Phản hồi của mô hình sai cấu trúc sáu phần/trích dẫn (sau các lần sửa nếu có). Không mang nội dung."""
    def __init__(self):
        super().__init__("invalid model output")


class SafeProviderError(Exception):
    def __init__(self, code, *, retryable=None, retry_after=None):
        self.code = code if code in CODES else "provider_http"
        self.retryable = (self.code in RETRYABLE_BY_DEFAULT) if retryable is None else bool(retryable)
        valid = (isinstance(retry_after, (int, float)) and not isinstance(retry_after, bool)
                 and math.isfinite(retry_after) and retry_after >= 0)
        self.retry_after = float(retry_after) if valid else None
        self.attempts = 1
        super().__init__(self.code)
