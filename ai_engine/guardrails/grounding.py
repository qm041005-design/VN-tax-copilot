"""SCRUM-54: kiểm tra "mặt chữ" của căn cứ pháp lý trong bản dự thảo và độ đầy đủ sáu phần.

Chỉ phát hiện ba loại bịa/gán nhầm có thể kiểm chứng máy móc, trong các mục authority/analysis:
  * Điều/Khoản/Điểm được nêu trong một nhận định không có trong chính các nguồn được dẫn cho nhận định đó;
  * số hiệu văn bản (vd. 48/2024/QH15) không có trong các nguồn được dẫn;
  * đoạn trích nguyên văn trong ngoặc kép không nằm trong các nguồn được dẫn.
Đây KHÔNG phải kiểm tra suy luận pháp lý (không chứng minh nguồn "hỗ trợ" nhận định); chuyên gia vẫn thẩm định.
Mã lỗi cố định, không chép lại nội dung do mô hình sinh ra.
"""
import os
import re
import unicodedata
from typing import Mapping, Sequence

CHECKED_SECTIONS = ("authority", "analysis")
SECTION_LABELS = {"issue": "Vấn đề pháp lý", "facts": "Sự kiện và giả định",
                  "limitations": "Giới hạn và lưu ý", "next_steps": "Bước nghiên cứu tiếp theo"}
MIN_QUOTE_CHARS = 15
BLOCK_MESSAGE = ("Câu trả lời nêu Điều/Khoản/Điểm, số hiệu văn bản hoặc đoạn trích không có trong nguồn được dẫn "
                 "cho nhận định đó; đã chặn kết quả để chuyên gia kiểm tra.")


def _fold(text):
    """NFKC + chữ thường + bỏ dấu tiếng Việt (đ -> d) để so khớp không phụ thuộc cách gõ dấu."""
    t = unicodedata.normalize("NFKC", str(text)).casefold().replace("đ", "d")
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def _squash(text):
    return re.sub(r"[^a-z0-9]+", " ", _fold(text)).strip()


_ARTICLE = re.compile(r"(?<![a-z0-9])dieu\s+(\d{1,3}[a-z]?)(?![a-z0-9])")
_CLAUSE = re.compile(r"(?<![a-z0-9])khoan\s+(\d{1,3})(?![a-z0-9])")
_POINT = re.compile(r"(?<![a-z0-9])diem\s+([a-z])(?![a-z0-9])")
_DOC = re.compile(r"(?<![a-z0-9/])(\d{1,4}/\d{4}/[a-z0-9]+(?:-[a-z0-9]+)*)(?![a-z0-9/])")
_LEAD_NUM = re.compile(r"^\s*(\d{1,3})\s*[.)]", re.M)
_LEAD_LETTER = re.compile(r"^\s*([a-zđ])\s*\)", re.M | re.I)
_QUOTES = (re.compile("“([^”]+)”"), re.compile('"([^"]+)"'), re.compile("«([^»]+)»"))


def _meta(value, pattern=r"\d{1,3}[a-z]?"):
    if value is None or isinstance(value, bool):
        return set()
    m = re.search(pattern, _fold(value))
    return {m.group(0)} if m else set()


def _evidence(passages):
    ev = {"article": set(), "clause": set(), "point": set(), "document": set(), "text": ""}
    texts = []
    for p in passages:
        raw = p.get("text") if isinstance(p.get("text"), str) else ""
        folded = _fold(raw)
        texts.append(raw)
        ev["article"] |= _meta(p.get("dieu")) | set(_ARTICLE.findall(folded))
        ev["clause"] |= _meta(p.get("khoan"), r"\d{1,3}") | set(_CLAUSE.findall(folded)) | set(_LEAD_NUM.findall(raw))
        ev["point"] |= _meta(p.get("diem"), r"[a-z]") | set(_POINT.findall(folded)) | {_fold(x) for x in _LEAD_LETTER.findall(raw)}
        ev["document"] |= set(_DOC.findall(folded))
        ident = p.get("legal_identifier")
        if isinstance(ident, str):
            ev["document"] |= set(_DOC.findall(_fold(ident))) | {re.sub(r"\s+", "", _fold(ident))}
    ev["text"] = _squash(" ".join(texts))
    return ev


def check_grounding(payload: Mapping, passages: Sequence[Mapping]) -> list[str]:
    """Trả danh sách mã vấn đề (đã khử trùng, sắp xếp). Rỗng = không phát hiện gán nhầm/bịa mặt chữ."""
    by_id = {str(p.get("passage_id")): p for p in passages}
    issues = set()
    for section in CHECKED_SECTIONS:
        for item in payload.get("sections", {}).get(section, []):
            cited = [by_id[str(i)] for i in item.get("citation_ids", []) if str(i) in by_id]
            if not cited:
                continue
            ev, text = _evidence(cited), item.get("text", "")
            folded = _fold(text)
            for kind, pattern in (("article", _ARTICLE), ("clause", _CLAUSE), ("point", _POINT)):
                if any(v not in ev[kind] for v in pattern.findall(folded)):
                    issues.add(kind + "_not_in_cited_sources")
            if any(d not in ev["document"] for d in _DOC.findall(folded)):
                issues.add("document_not_in_cited_sources")
            for pattern in _QUOTES:
                for quote in pattern.findall(text):
                    q = _squash(quote)
                    if len(q) >= MIN_QUOTE_CHARS and q not in ev["text"]:
                        issues.add("quote_not_in_cited_sources")
    return sorted(issues)


def grounding_mode():
    """block (mặc định): chặn kết quả; warn: giữ bản dự thảo nhưng thêm cảnh báo."""
    return "warn" if os.environ.get("RESEARCH_GROUNDING_MODE", "block").strip().lower() == "warn" else "block"


def section_warnings(payload: Mapping) -> list[str]:
    """Cảnh báo (không chặn) khi bản dự thảo thiếu nội dung ở các phần ngoài authority/analysis."""
    sections = payload.get("sections", {})
    return [f"Phần “{label}” chưa có nội dung; chuyên gia cần bổ sung trước khi sử dụng."
            for name, label in SECTION_LABELS.items() if not sections.get(name)]


def grounding_problem(payload: dict, passages: Sequence[Mapping]) -> str | None:
    """Trả thông báo chặn (chế độ block) hoặc None. Chế độ warn ghi cảnh báo vào payload và trả None."""
    issues = check_grounding(payload, passages)
    if not issues:
        return None
    if grounding_mode() == "warn":
        payload.setdefault("warnings", []).append(
            "Cảnh báo kiểm tra căn cứ (" + ", ".join(issues) + "): nội dung nêu căn cứ không có trong nguồn được dẫn.")
        return None
    return BLOCK_MESSAGE
