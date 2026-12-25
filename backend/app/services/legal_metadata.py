"""Shared conversion for parser/backend/guardrail boundaries."""
import calendar
import re
import unicodedata
from datetime import date, datetime

WHOLE_TAX = {"thuế thu nhập doanh nghiệp", "thuế thu nhập cá nhân", "thuế giá trị gia tăng"}
INCOME = re.compile(r"\b(?:kinh doanh|lương(?!\s+thực)|tiền công)\b")
OTHER_INCOME = re.compile(r"chuyển nhượng|đầu tư vốn|trúng thưởng|bản quyền|nhượng quyền|thừa kế|quà tặng")
NON_RESIDENT = re.compile(r"không\s+(?:phải\s+)?(?:là\s+)?(?:cá nhân\s+)?cư trú")


def in_scope(scope, text):
    """Câu hỏi có thuộc phạm vi ngoại lệ không. Không chắc (lẫn loại thu nhập khác, phạm vi lạ) -> False: dùng ngày hiệu lực chung.
    shortcut: so từ khóa; phạm vi viết kiểu khác thì phải thêm từ vào các mẫu trên."""
    scope, text = (unicodedata.normalize("NFC", v or "").casefold().strip() for v in (scope, text))
    if scope in WHOLE_TAX:
        return True
    if "cư trú" in scope and NON_RESIDENT.search(text):
        return False
    return bool(set(INCOME.findall(scope)) & set(INCOME.findall(text))) and not OTHER_INCOME.search(text)


def tax_year_exception(rules, text, tax_period):
    """Ngoại lệ kỳ áp dụng (LegalDocument.applicability) dùng được cho câu hỏi này; không có kỳ thuế thì không áp dụng."""
    bounds = period_bounds(tax_period)
    return next((a for a in rules or ()
                 if bounds and a.first_tax_year <= bounds[0].year and in_scope(a.scope, text)), None)


def effective_from(chunk, text, tax_period):
    """Ngày bắt đầu áp dụng của đoạn cho câu hỏi. Đoạn có ngày riêng khác văn bản thì giữ ngày riêng."""
    general = getattr(chunk.document, "effective_date", None)
    own = getattr(chunk, "effective_date", None) or general
    exception = tax_year_exception(getattr(chunk.document, "applicability", None), text, tax_period)
    if exception and own and own == general:
        return min(own, datetime(exception.first_tax_year, 1, 1))
    return own


def date_status(effective, expiry, as_of):
    """Trạng thái hiệu lực suy ra từ ngày tại as_of; không phải xác minh pháp lý."""
    day = lambda v: v.date() if isinstance(v, datetime) else v
    effective, expiry, as_of = day(effective), day(expiry), day(as_of)
    if expiry is not None and as_of >= expiry:
        return "HET_HIEU_LUC"
    if effective is None:
        return "CHUA_XAC_DINH"
    return "CHUA_CO_HIEU_LUC" if as_of < effective else "CON_HIEU_LUC"


def clause_label(value):
    if value is None:
        return None
    label = str(value).strip()
    return None if label in {"", "0"} else label


def period_bounds(value):
    """Inclusive bounds for explicit year/month/quarter; never guess free text."""
    if not value:
        return None
    value = value.strip()
    if re.fullmatch(r"\d{4}", value):
        year = int(value)
        return date(year, 1, 1), date(year, 12, 31)
    if re.fullmatch(r"\d{4}-\d{2}", value):
        year, month = map(int, value.split("-"))
        return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])
    if re.fullmatch(r"\d{4}-Q[1-4]", value):
        year, quarter = int(value[:4]), int(value[-1])
        month = quarter * 3
        return date(year, month - 2, 1), date(year, month, calendar.monthrange(year, month)[1])
    raise ValueError("Kỳ thuế cần dạng YYYY, YYYY-MM hoặc YYYY-Q1..Q4.")
