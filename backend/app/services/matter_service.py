"""
app/services/matter_service.py  –  LOGIC NGHIỆP VỤ (làm việc với database)
==========================================================================
Tầng "service" chứa mọi thao tác DB: tạo, tìm, sửa hồ sơ, lưu lịch sử...
Endpoint (app/api) CHỈ nhận request rồi gọi hàm ở đây -> dễ test, dễ tái sử dụng,
và sau này module khác (vd export DOCX) có thể gọi lại mà không đi qua HTTP.

QUY TẮC VÀNG: mọi truy vấn đều có điều kiện `tenant_id == user.tenant_id`.
Nhờ vậy người của tổ chức A không bao giờ thấy dữ liệu của tổ chức B.
"""
import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.security import CurrentUser
from app.models import AuditLog, Matter, MatterStatus, ResearchHistory, ReviewStatus
from app.schemas.matter import HistoryCreate, MatterCreate, MatterUpdate, ReviewCreate
from app.models.base_mixins import utcnow
from ai_engine.guardrails import redact_text

# Giá trị đặc biệt của tham số `status` ở danh sách: không lọc theo trạng thái (gồm cả đã archive)
STATUS_ALL = "all"


def _audit(db: Session, user: CurrentUser, action: str, rtype: str, rid, detail: dict | None = None):
    """
    Thêm 1 dòng nhật ký kiểm toán vào session hiện tại.
    LƯU Ý: hàm này chỉ `add`, KHÔNG commit -> dòng audit được lưu CÙNG giao dịch với
    thao tác chính (hoặc cùng thành công, hoặc cùng bị hủy), không bao giờ lệch nhau.
    """
    db.add(AuditLog(tenant_id=user.tenant_id, actor=user.user_id, action=action,
                    resource_type=rtype, resource_id=str(rid), detail=detail or {}))


def create_matter(db: Session, user: CurrentUser, data: MatterCreate) -> Matter:
    """Tạo hồ sơ mới. tenant_id và created_by lấy từ người đang gọi (không tin client gửi)."""
    matter = Matter(
        tenant_id=user.tenant_id,
        created_by=user.user_id,
        title=data.title,
        client_name=data.client_name,
        description=data.description,
        tax_types=[t.value for t in data.tax_types],  # Enum -> chuỗi "VAT"/"CIT"/"PIT"
        tax_period=data.tax_period,
    )
    db.add(matter)
    db.flush()  # đẩy xuống DB để có matter.id dùng cho audit, nhưng CHƯA commit
    _audit(db, user, "matter.create", "matter", matter.id, {"title": matter.title})
    db.commit()          # lưu thật cả matter + audit
    db.refresh(matter)   # nạp lại để có đủ giá trị DB tự sinh (created_at...)
    return matter


def list_matters(db: Session, user: CurrentUser, status: str | None, q: str | None,
                 limit: int, offset: int) -> tuple[list[Matter], int]:
    """
    Danh sách hồ sơ của tenant, có lọc + phân trang.
      status : "active" | "archived" | "all". None (không truyền) = "active":
               hồ sơ đã archive bị ẩn khỏi danh sách mặc định (đúng mô tả ở MatterStatus.ARCHIVED).
               Muốn xem cả hồ sơ đã archive thì truyền status="all" hoặc "archived".
      q      : từ khóa tìm trong tên hồ sơ hoặc tên khách hàng (không phân biệt hoa/thường)
      limit/offset : phân trang (lấy `limit` dòng, bỏ qua `offset` dòng đầu)
    Trả về (danh_sách, tổng_số_khớp_điều_kiện) – tổng số để frontend biết có bao nhiêu trang.
    """
    stmt = select(Matter).where(Matter.tenant_id == user.tenant_id)
    if status is None:
        status = MatterStatus.ACTIVE.value
    if status != STATUS_ALL:
        stmt = stmt.where(Matter.status == status)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(Matter.title.ilike(like) | Matter.client_name.ilike(like))
    # Đếm tổng trước khi cắt trang
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    # Hồ sơ cập nhật gần nhất lên đầu
    items = db.scalars(stmt.order_by(Matter.updated_at.desc()).limit(limit).offset(offset)).all()
    return list(items), total


def get_matter(db: Session, user: CurrentUser, matter_id: uuid.UUID) -> Matter | None:
    """
    Lấy 1 hồ sơ theo ID, CÓ lọc tenant.
    Hồ sơ của tenant khác -> trả None (endpoint sẽ báo 404, không báo 403)
    để người ngoài không biết được hồ sơ đó có tồn tại hay không.
    """
    return db.scalar(select(Matter).where(Matter.id == matter_id, Matter.tenant_id == user.tenant_id))


def update_matter(db: Session, user: CurrentUser, matter: Matter, data: MatterUpdate) -> Matter:
    """Sửa hồ sơ. Chỉ cập nhật các trường client thực sự gửi lên (exclude_unset=True)."""
    changes = data.model_dump(exclude_unset=True)
    # tax_types là list Enum -> đổi sang list chuỗi trước khi lưu JSON
    if "tax_types" in changes and changes["tax_types"] is not None:
        changes["tax_types"] = [t.value if hasattr(t, "value") else t for t in changes["tax_types"]]
    for k, v in changes.items():
        setattr(matter, k, v)
    _audit(db, user, "matter.update", "matter", matter.id, {"fields": list(changes)})
    db.commit()
    db.refresh(matter)
    return matter


def archive_matter(db: Session, user: CurrentUser, matter: Matter) -> Matter:
    """
    "Xóa mềm": chỉ đổi status -> archived, KHÔNG xóa dòng khỏi DB.
    Lý do: dữ liệu hồ sơ thuế cần giữ để kiểm toán (RFP: giữ hồ sơ nghiên cứu 24 tháng).
    """
    matter.status = MatterStatus.ARCHIVED.value
    _audit(db, user, "matter.archive", "matter", matter.id)
    db.commit()
    db.refresh(matter)
    return matter


def add_history(db: Session, user: CurrentUser, matter: Matter, data: HistoryCreate, *, guardrail_audit: dict | None = None) -> ResearchHistory:
    """
    Lưu 1 lượt tra cứu (câu hỏi + trả lời + trích dẫn) vào hồ sơ.
    Nếu client không gửi tax_period thì lấy kỳ thuế mặc định của hồ sơ.
    Hàm này chỉ LƯU kết quả; việc sinh câu trả lời là của nhóm AI (Retrieval + Prompt).
    """
    item = ResearchHistory(
        matter_id=matter.id,
        tenant_id=user.tenant_id,
        actor=user.user_id,
        question=data.question,
        tax_type=data.tax_type.value if data.tax_type else None,
        tax_period=data.tax_period or matter.tax_period,
        research_as_of=data.research_as_of,
        material_facts=data.material_facts,
        clarification_scenario=data.clarification_scenario,
        case_facts=data.case_facts or None,
        answer=data.answer,
        citations=[c.model_dump() for c in data.citations],  # object Citation -> dict để lưu JSON
        warnings=data.warnings,
        research_result=data.research_result,
    )
    db.add(item)
    db.flush()
    _audit(db, user, "history.create", "research_history", item.id, {"matter_id": str(matter.id)})
    if guardrail_audit is not None:
        _audit(db, user, "research.guardrail", "research_history", item.id, guardrail_audit)
    db.commit()
    db.refresh(item)
    return item


def list_history(db: Session, user: CurrentUser, matter: Matter, limit: int, offset: int):
    """Lịch sử tra cứu của 1 hồ sơ, mới nhất trước, có phân trang. Trả (danh_sách, tổng)."""
    stmt = select(ResearchHistory).where(
        ResearchHistory.matter_id == matter.id, ResearchHistory.tenant_id == user.tenant_id
    )
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(stmt.order_by(ResearchHistory.created_at.desc()).limit(limit).offset(offset)).all()
    return list(items), total


def get_history(db: Session, user: CurrentUser, matter: Matter, history_id: uuid.UUID) -> ResearchHistory | None:
    """1 lượt tra cứu của hồ sơ, CÓ lọc tenant. Không thuộc hồ sơ / khác tenant -> None (endpoint trả 404)."""
    return db.scalar(select(ResearchHistory).where(
        ResearchHistory.id == history_id, ResearchHistory.matter_id == matter.id,
        ResearchHistory.tenant_id == user.tenant_id))


def log_export(db: Session, user: CurrentUser, item: ResearchHistory) -> None:
    """Ghi audit việc xuất báo cáo Word (RFP: log cả hành động xuất tài liệu)."""
    _audit(db, user, "history.export_docx", "research_history", item.id, {"matter_id": str(item.matter_id)})
    db.commit()


def review_history(db: Session, user: CurrentUser, item: ResearchHistory, data: ReviewCreate) -> ResearchHistory:
    """Chuyên gia phê duyệt / từ chối 1 bản nháp (RFP RES 08). Chỉ một lần; sai điều kiện -> ValueError (409).
    shortcut: chưa có vai trò reviewer (SEC 01) nên ai trong tổ chức cũng duyệt được, kể cả người tra cứu."""
    if (item.research_result or {}).get("status") != "draft":
        raise ValueError("Chỉ thẩm định được bản nháp có nội dung (lượt hỏi lại / từ chối trả lời không có gì để duyệt)")
    note = redact_text(data.note).text if data.note else None
    # UPDATE có điều kiện: hai người bấm cùng lúc thì chỉ một người thành công
    done = db.execute(update(ResearchHistory).where(
        ResearchHistory.id == item.id, ResearchHistory.tenant_id == user.tenant_id,
        ResearchHistory.review_status.in_([ReviewStatus.DRAFT.value, ReviewStatus.UNDER_REVIEW.value]),
    ).values(review_status=data.decision, reviewed_by=user.user_id, reviewed_at=utcnow(), review_note=note)).rowcount
    if not done:
        db.rollback()
        raise ValueError("Lượt tra cứu đã được thẩm định trước đó")
    _audit(db, user, "history.review", "research_history", item.id,
           {"matter_id": str(item.matter_id), "decision": data.decision})
    db.commit()
    db.refresh(item)
    return item
