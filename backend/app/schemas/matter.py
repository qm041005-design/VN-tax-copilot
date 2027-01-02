"""
app/schemas/matter.py  –  "HỢP ĐỒNG" DỮ LIỆU VÀO/RA CỦA API (Pydantic)
=====================================================================
Schema ≠ Model:
    - Model  (app/models)  : cấu trúc BẢNG trong database.
    - Schema (file này)    : hình dạng JSON mà client GỬI LÊN (request) và NHẬN VỀ (response).
Pydantic tự động:
    * kiểm tra dữ liệu (thiếu trường, sai kiểu, rỗng... -> trả HTTP 422)
    * sinh tài liệu Swagger (kèm ví dụ `examples`)
    * chuyển model DB -> JSON khi trả response (nhờ from_attributes=True)

Quy ước đặt tên:  XxxCreate = body khi tạo;  XxxUpdate = body khi sửa (mọi trường tùy chọn);
                  XxxOut   = dữ liệu trả về.
Frontend (bạn số 9) có thể dựa vào các schema này để định nghĩa kiểu TypeScript.
"""
import uuid
from datetime import datetime
from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from app.services.legal_metadata import period_bounds


class TaxType(str, Enum):
    """3 sắc thuế trong phạm vi RFP. Gửi giá trị khác -> bị từ chối (422)."""
    VAT = "VAT"  # Thuế GTGT
    CIT = "CIT"  # Thuế TNDN
    PIT = "PIT"  # Thuế TNCN


# Dữ kiện bổ sung khi hỏi làm rõ (khớp ai_engine/guardrails/clarification.py và frontend CaseFacts)
ClarificationScenario = Literal["goods_rate", "residency"]
CASE_FACT_KEYS = {"goods_description", "transaction_type", "transaction_date",
                  "presence_period", "accommodation", "foreign_residency"}


def check_case_facts(values):
    if values and (set(values) - CASE_FACT_KEYS or any(len(v) > 2000 for v in values.values())):
        raise ValueError("case_facts contains unknown or oversized fields")
    return values


# Chuỗi bắt buộc có nội dung: pydantic BỎ khoảng trắng đầu/cuối TRƯỚC, rồi mới kiểm tra độ dài.
# -> "   " thành "" và bị từ chối (422); "  Hồ sơ A " được lưu là "Hồ sơ A".
# (Chỉ min_length=1 thì chuỗi toàn dấu cách vẫn lọt qua.) 255 khớp String(255) của cột DB.
NonBlankStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]


# ----------------------------- MATTER -----------------------------
def valid_period(v):
    """Kỳ thuế sai định dạng làm hỏng mọi lượt tra cứu của hồ sơ -> chặn ngay khi lưu (YYYY, YYYY-MM, YYYY-Qn)."""
    if v:
        period_bounds(v)  # ValueError -> 422
        v = v.strip()
    return v


Recipient = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=3, max_length=200)]


class MatterCreate(BaseModel):
    """Body của POST /api/v1/matters (tạo hồ sơ)."""
    title: NonBlankStr = Field(examples=["Khấu trừ VAT đầu vào quý 1/2026"])
    client_name: NonBlankStr = Field(examples=["Công ty TNHH ABC"])
    description: str | None = None
    tax_types: list[TaxType] = Field(default_factory=list)
    tax_period: str | None = Field(default=None, max_length=32, examples=["2026"])
    allowed_recipients: list[Recipient] = Field(default_factory=list, max_length=20,
                                                examples=[["ketoan@abc.vn"]])

    _period = field_validator("tax_period")(lambda cls, v: valid_period(v))


class MatterUpdate(BaseModel):
    """
    Body của PATCH /api/v1/matters/{id}. Chỉ gửi trường nào muốn đổi; trường không gửi sẽ giữ nguyên.

    Phân biệt "không gửi" và "gửi null":
        - description, tax_period: cột DB cho phép NULL -> gửi null nghĩa là XÓA giá trị (hợp lệ).
        - title, client_name, tax_types: cột DB KHÔNG cho NULL -> gửi null bị từ chối 422
          (trước đây lọt xuống DB và gây lỗi 500).
    """
    title: NonBlankStr | None = None
    client_name: NonBlankStr | None = None
    description: str | None = None
    tax_types: list[TaxType] | None = None
    tax_period: str | None = Field(default=None, max_length=32)
    allowed_recipients: list[Recipient] | None = Field(default=None, max_length=20)

    _period = field_validator("tax_period")(lambda cls, v: valid_period(v))

    @field_validator("title", "client_name", "tax_types", "allowed_recipients")
    @classmethod
    def not_null(cls, v, info):
        """Chỉ chạy khi client CÓ gửi trường này (trường không gửi không bị kiểm tra)."""
        if v is None:
            raise ValueError(f"{info.field_name} không được là null")
        return v


class MatterOut(BaseModel):
    """Một hồ sơ trả về cho client."""
    model_config = ConfigDict(from_attributes=True)  # cho phép đọc trực tiếp từ object SQLAlchemy

    id: uuid.UUID
    tenant_id: str
    title: str
    client_name: str
    description: str | None
    tax_types: list[str]
    tax_period: str | None
    allowed_recipients: list[str] = []
    legal_hold: bool = False
    status: str
    created_by: str
    created_at: datetime
    updated_at: datetime


class MatterDetail(MatterOut):
    """GET /matters/{id}: thêm quyền xuất của NGƯỜI ĐANG GỌI trên hồ sơ này để giao diện bật / tắt nút Word, PDF, JSON."""
    can_export: bool = False
    can_export_json: bool = False


class MatterList(BaseModel):
    """Kết quả danh sách có phân trang: items + tổng số bản ghi để frontend vẽ nút trang."""
    items: list[MatterOut]
    total: int
    limit: int
    offset: int


# ------------------------ RESEARCH HISTORY ------------------------
class Citation(BaseModel):
    """
    Một trích dẫn pháp lý ở mức Điều – Khoản – Điểm (CIT 01 trong RFP).
    Cấu trúc này sẽ được nhóm AI (nhóm 7) và Frontend (Citation Drawer) dùng chung,
    nếu cần thêm trường (vd version, effective_from) thì sửa ở đây và báo cả nhóm.
    """
    source_id: str
    title: str | None = None
    legal_identifier: str | None = Field(default=None, examples=["48/2024/QH15"])
    dieu: str | None = None
    khoan: str | None = None
    diem: str | None = None
    url: str | None = None


class HistoryCreate(BaseModel):
    """Body của POST /api/v1/matters/{id}/history (lưu 1 lượt tra cứu)."""
    question: str = Field(min_length=1)
    tax_type: TaxType | None = None
    tax_period: str | None = Field(default=None, max_length=32)   # bỏ trống -> tự lấy kỳ thuế của hồ sơ
    research_as_of: str | None = Field(default=None, max_length=32)  # cột DB String(32): quá dài -> 422 thay vì 500
    material_facts: str | None = None
    clarification_scenario: ClarificationScenario | None = None
    case_facts: dict[str, str] | None = None
    answer: str | None = None
    citations: list[Citation] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    research_result: dict | None = None  # chỉ API /research điền (kết quả 6 phần của guardrails)

    _facts = field_validator("case_facts")(lambda cls, v: check_case_facts(v))

    @field_validator("question")
    @classmethod
    def not_blank(cls, v: str) -> str:
        """min_length=1 vẫn cho qua chuỗi toàn dấu cách "   " -> chặn thêm ở đây."""
        if not v.strip():
            raise ValueError("question không được để trống")
        return v


class HistoryOut(BaseModel):
    """Một lượt tra cứu trả về cho client."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    matter_id: uuid.UUID
    actor: str
    question: str
    tax_type: str | None
    tax_period: str | None
    research_as_of: str | None
    material_facts: str | None
    clarification_scenario: str | None = None
    case_facts: dict[str, str] | None = None
    answer: str | None
    citations: list[dict]
    warnings: list[str]
    research_result: dict | None = None
    provenance: dict | None = None
    review_status: str
    submitted_by: str | None = None
    submitted_at: datetime | None = None
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None
    review_note: str | None = None
    answer_version: int
    previous_version_id: uuid.UUID | None = None
    revision_note: str | None = None
    created_at: datetime


class ReviewQueueItem(BaseModel):
    """Một bản đang chờ thẩm định trong hàng chờ của người thẩm định (không kèm nội dung trả lời;
    mở GET /matters/{matter_id}/history để đọc, lượt đọc đó được ghi nhật ký)."""
    id: uuid.UUID
    matter_id: uuid.UUID
    matter_title: str
    client_name: str
    question: str
    answer_version: int
    actor: str
    submitted_by: str | None
    submitted_at: datetime | None


class RevisionCreate(BaseModel):
    """Body của POST /matters/{id}/history/{hid}/revisions: sửa 6 phần của bản nháp -> phiên bản mới, phải duyệt lại.
    sections giống research_result.sections: {"issue": [{"text": "...", "citation_ids": ["12"]}], ...} đủ 6 khóa."""
    sections: dict
    note: str = Field(min_length=1, max_length=2000, examples=["Bổ sung điều kiện áp dụng 0% theo ý kiến chuyên gia"])

    @field_validator("note")
    @classmethod
    def note_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Sửa bản nháp phải ghi lý do (note)")
        return v.strip()


class ReviewCreate(BaseModel):
    """Body của POST /matters/{id}/history/{hid}/review: chuyên gia phê duyệt hoặc từ chối bản nháp."""
    decision: Literal["approved", "rejected"]
    note: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def reject_needs_reason(self):
        if self.note is not None:
            self.note = self.note.strip() or None
        if self.decision == "rejected" and not self.note:
            raise ValueError("Từ chối phải ghi lý do (note)")
        return self
