"""SCRUM-54: phân biệt câu hỏi TRA CỨU điều luật và câu hỏi TƯ VẤN TÌNH HUỐNG.

Mục đích duy nhất: tránh hỏi bổ sung không cần thiết cho câu hỏi tra cứu.
Thiết kế bảo thủ: mặc định là "situational" (giữ hành vi cũ). Chỉ trả "lookup"
khi câu hỏi nêu rõ một điều khoản/số hiệu văn bản VÀ không có dấu hiệu tình huống
cụ thể (ngôi thứ nhất, số tiền, giả định, hồ sơ vụ việc). Phân loại sai về phía
"situational" chỉ gây thêm một câu hỏi; phân loại sai về phía "lookup" mới nguy hiểm.

Không thay thế bộ đánh giá căn cứ: thiếu dữ kiện thật sự vẫn bị chặn ở bước
assessor (reason_code=missing_facts -> clarify) và bước kiểm tra trích dẫn.
"""
import re
import unicodedata
from typing import Mapping

LOOKUP = "lookup"
SITUATIONAL = "situational"

# Có tham chiếu cụ thể: "Điều 9", "khoản 2", "điểm a" hoặc số hiệu "48/2024/QH15", "70/2025/NĐ-CP".
_LEGAL_REF = re.compile(
    r"(?<!\w)(?:điều|khoản|điểm)\s+\d+[a-zđ]?(?!\w)"
    r"|(?<!\w)\d{1,4}/\d{4}/[a-zđ0-9][a-zđ0-9-]*(?!\w)"
    r"|(?<!\w)\d{1,4}/\d{4}/(?:tt|nđ|nq|qđ)-[a-zđ0-9-]+(?!\w)"
    # Dạng rút gọn có từ khóa văn bản: "Luật 109/2025", "Nghị định số 70/2025" (không khớp ngày/tháng như "3/2025").
    r"|(?<!\w)(?:bộ luật|luật|nghị định|thông tư|nghị quyết)\s+(?:số\s+)?\d{1,4}/\d{4}(?![/\w])",
    re.I,
)

# Dấu hiệu tình huống cụ thể: có chủ thể/giả định/hồ sơ => cần dữ kiện, không phải tra cứu thuần túy.
_SITUATIONAL_MARKERS = (
    "tôi", "chúng tôi", "của tôi", "công ty", "doanh nghiệp tôi", "khách hàng", "đơn vị tôi",
    # "trường hợp nào"/"tình huống nào" là cách hỏi tra cứu quen thuộc; chỉ cụm trỏ vào tình huống cụ thể mới tính.
    "trường hợp này", "trường hợp sau", "trường hợp của", "trường hợp cụ thể", "trường hợp dưới đây",
    "tình huống này", "tình huống sau", "tình huống của", "tình huống cụ thể", "tình huống dưới đây",
    "giả sử", "nếu ", "hợp đồng", "hóa đơn số",
    "có được", "có phải", "có nên", "có bị", "phải nộp", "được khấu trừ",
    # Chỉ các mệnh lệnh tính toán. "áp dụng cho kỳ nào" và "kỳ tính thuế" là cách hỏi tra cứu quen thuộc.
    "hãy tính", "tính thuế cho", "tính giúp", "tính hộ", "tính số thuế", "xác định giúp", "ông ", "bà ",
)
_AMOUNT = re.compile(r"\d[\d.,]*\s*(?:triệu|tỷ|nghìn|ngàn|đồng|vnd|usd)\b", re.I)
_DATE = re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b")


def classify_intent(question: str, *, scenario: str | None = None,
                    case_facts: Mapping[str, str] | None = None,
                    material_facts: str | None = None) -> str:
    """Trả "lookup" hoặc "situational". Không bao giờ ném lỗi vì dữ liệu người dùng."""
    if not isinstance(question, str) or not question.strip():
        return SITUATIONAL
    # Người dùng/máy chủ đã chọn kịch bản hoặc cung cấp dữ kiện => đây là tình huống cụ thể.
    if scenario or case_facts or (isinstance(material_facts, str) and material_facts.strip()):
        return SITUATIONAL
    text = unicodedata.normalize("NFKC", unicodedata.normalize("NFC", question)).casefold()
    if not _LEGAL_REF.search(text):
        return SITUATIONAL
    if _AMOUNT.search(text) or _DATE.search(text):
        return SITUATIONAL
    # Bỏ dấu câu để "tôi," hay "(công ty)" vẫn khớp dấu hiệu tình huống.
    words = " " + re.sub(r"[^\w]+", " ", text) + " "
    if any(f" {m.strip()} " in words for m in _SITUATIONAL_MARKERS):
        return SITUATIONAL
    return LOOKUP
