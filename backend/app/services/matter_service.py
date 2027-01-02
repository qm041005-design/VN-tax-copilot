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
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.request_context import current_request_id
from app.core.security import CurrentUser
from app.models import AuditLog, Matter, MatterAccess, MatterStatus, ResearchHistory, ReviewStatus, User
from app.schemas.matter import HistoryCreate, MatterCreate, MatterUpdate, ReviewCreate, RevisionCreate
from app.models.base_mixins import utcnow
from ai_engine.guardrails import redact_text, validate_output

# Giá trị đặc biệt của tham số `status` ở danh sách: không lọc theo trạng thái (gồm cả đã archive)
STATUS_ALL = "all"


def _audit(db: Session, user: CurrentUser, action: str, rtype: str, rid, detail: dict | None = None):
    """
    Thêm 1 dòng nhật ký kiểm toán vào session hiện tại.
    LƯU Ý: hàm này chỉ `add`, KHÔNG commit -> dòng audit được lưu CÙNG giao dịch với
    thao tác chính (hoặc cùng thành công, hoặc cùng bị hủy), không bao giờ lệch nhau.
    """
    detail = dict(detail or {})
    if current_request_id.get():
        detail["request_id"] = current_request_id.get()  # RFP ARC 04: lần theo request từ audit
    db.add(AuditLog(tenant_id=user.tenant_id, actor=user.user_id, action=action,
                    resource_type=rtype, resource_id=str(rid), detail=detail))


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
        allowed_recipients=list(dict.fromkeys(data.allowed_recipients)),
    )
    db.add(matter)
    db.flush()  # đẩy xuống DB để có matter.id dùng cho audit, nhưng CHƯA commit
    _audit(db, user, "matter.create", "matter", matter.id, {"title": matter.title})
    db.commit()          # lưu thật cả matter + audit
    db.refresh(matter)   # nạp lại để có đủ giá trị DB tự sinh (created_at...)
    return matter


def _visible(user: CurrentUser, content: bool = True):
    """RFP SEC 01 (matter isolation): mỗi người chỉ thấy hồ sơ mình tạo hoặc được quản trị cấp quyền / phân công
    (bảng matter_access). Quản trị thấy danh sách + thông tin mọi hồ sơ để phân công (content=False), nhưng muốn đọc
    nội dung (lịch sử, tra cứu, xuất file, duyệt) thì cũng phải được cấp quyền như mọi người -> có dấu vết trong log."""
    cond = Matter.tenant_id == user.tenant_id
    if user.is_admin and not content:
        return cond
    granted = select(MatterAccess.matter_id).where(MatterAccess.user_id == user.user_id,
                                                   MatterAccess.tenant_id == user.tenant_id)
    return cond & ((Matter.created_by == user.user_id) | Matter.id.in_(granted))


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
    stmt = select(Matter).where(_visible(user, content=False))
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


def get_matter(db: Session, user: CurrentUser, matter_id: uuid.UUID, content: bool = True) -> Matter | None:
    """
    Lấy 1 hồ sơ theo ID, CÓ lọc tenant và quyền xem (_visible).
    Hồ sơ của tenant khác -> trả None (endpoint sẽ báo 404, không báo 403)
    để người ngoài không biết được hồ sơ đó có tồn tại hay không.
    """
    return db.scalar(select(Matter).where(Matter.id == matter_id, _visible(user, content)))


def can_export(db: Session, user: CurrentUser, matter: Matter, flag: str) -> bool:
    """Q11 / Q11b: xuất báo cáo (flag="can_export") hay xuất JSON ("can_export_json") cần quyền cấp riêng trên đúng
    hồ sơ, cho cả 4 vai trò. Kiểm tra lại mỗi lần tải nên thu hồi quyền là chặn ngay, kể cả liên kết cũ (KT12, KT24).
    shortcut: người tạo hồ sơ mặc định có cả hai quyền xuất trên hồ sơ của mình; công ty muốn chặt hơn thì bỏ dòng đó."""
    if matter.created_by == user.user_id:
        return True
    row = db.get(MatterAccess, (matter.id, user.user_id))
    return bool(row and row.tenant_id == user.tenant_id and getattr(row, flag))


def update_matter(db: Session, user: CurrentUser, matter: Matter, data: MatterUpdate) -> Matter:
    """Sửa hồ sơ. Chỉ cập nhật các trường client thực sự gửi lên (exclude_unset=True)."""
    changes = data.model_dump(exclude_unset=True)
    # tax_types là list Enum -> đổi sang list chuỗi trước khi lưu JSON
    if "tax_types" in changes and changes["tax_types"] is not None:
        changes["tax_types"] = [t.value if hasattr(t, "value") else t for t in changes["tax_types"]]
    if changes.get("allowed_recipients") is not None:
        changes["allowed_recipients"] = list(dict.fromkeys(changes["allowed_recipients"]))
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


def add_history(db: Session, user: CurrentUser, matter: Matter, data: HistoryCreate, *, guardrail_audit: dict | None = None,
                provenance: dict | None = None) -> ResearchHistory:
    """
    Lưu 1 lượt tra cứu (câu hỏi + trả lời + trích dẫn) vào hồ sơ.
    Nếu client không gửi tax_period thì lấy kỳ thuế mặc định của hồ sơ.
    Hàm này chỉ LƯU kết quả; việc sinh câu trả lời là của nhóm AI (Retrieval + Prompt).
    """
    item = ResearchHistory(
        matter_id=matter.id,
        tenant_id=user.tenant_id,
        actor=user.user_id,
        question=redact_text(data.question).text,  # che CCCD/SĐT/email cả khi lưu tay, không chỉ qua /research
        tax_type=data.tax_type.value if data.tax_type else None,
        tax_period=data.tax_period or matter.tax_period,
        research_as_of=data.research_as_of,
        material_facts=redact_text(data.material_facts).text if data.material_facts else None,
        clarification_scenario=data.clarification_scenario,
        case_facts={k: redact_text(v).text for k, v in data.case_facts.items()} if data.case_facts else None,
        answer=redact_text(data.answer).text if data.answer else None,
        citations=[c.model_dump() for c in data.citations],  # object Citation -> dict để lưu JSON
        warnings=data.warnings,
        research_result=data.research_result,
        provenance=provenance,  # chỉ /research truyền vào; client không tự khai được (DAT 03)
    )
    db.add(item)
    db.flush()
    _audit(db, user, "history.create", "research_history", item.id,
           {"matter_id": str(matter.id), "source_ids": [str(c.get("source_id")) for c in item.citations or []]})
    if guardrail_audit is not None:
        _audit(db, user, "research.guardrail", "research_history", item.id, guardrail_audit)
    db.commit()
    db.refresh(item)
    return item


def research_count_last_hour(db: Session, user: CurrentUser) -> int:
    """Số lượt tra cứu người này đã lưu trong 60 phút qua (đếm trong DB nên đúng cả khi chạy nhiều worker)."""
    since = utcnow() - timedelta(hours=1)
    return db.scalar(select(func.count()).select_from(ResearchHistory).where(
        ResearchHistory.tenant_id == user.tenant_id, ResearchHistory.actor == user.user_id,
        ResearchHistory.created_at >= since)) or 0


def log_denied(user: CurrentUser, method: str, path: str, reason: str) -> None:
    """RFP SEC 04 / DAT 04 / OPS 01: ghi lại quyết định từ chối quyền (403) vào nhật ký, session riêng vì request đã lỗi."""
    from app.core.database import SessionLocal
    with SessionLocal() as db:
        # resource_id chỉ chứa 64 ký tự, PostgreSQL từ chối ghi nếu dài hơn -> đường dẫn đầy đủ nằm trong detail
        call = f"{method} {path}"
        _audit(db, user, "access.denied", "endpoint", call[:64], {"reason": reason[:200], "request": call[:200]})
        db.commit()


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


def log_export(db: Session, user: CurrentUser, item: ResearchHistory, fmt: str = "docx", channel: str = "tai_ve",
               recipient: str | None = None) -> None:
    """Ghi audit việc xuất báo cáo Word / PDF: ai, phiên bản nào, trạng thái duyệt, kênh và người nhận (KT07, KT09)."""
    _audit(db, user, f"history.export_{fmt}", "research_history", item.id,
           {"matter_id": str(item.matter_id), "version": item.answer_version, "review_status": item.review_status,
            "channel": channel, "recipient": recipient})
    db.commit()


def log_login(db: Session, user: CurrentUser) -> None:
    """Ghi audit đăng nhập thành công (RFP SEC 04: ai vào hệ thống, lúc nào)."""
    _audit(db, user, "auth.login", "user", user.user_id)
    db.commit()


def log_view(db: Session, user: CurrentUser, matter: Matter, what: str) -> None:
    """RFP SEC 04: ghi lại ai đã XEM hồ sơ (chi tiết / lịch sử), không chỉ ai sửa."""
    _audit(db, user, f"{what}.view", "matter", matter.id)
    db.commit()


def log_logout(db: Session, user: CurrentUser) -> None:
    _audit(db, user, "auth.logout", "user", user.user_id)
    db.commit()


def log_login_failed(db: Session, username: str) -> None:
    """Đăng nhập sai (RFP OPS 01: theo dõi truy cập bị từ chối). Tên lạ không có tổ chức -> ghi tenant "-"."""
    account = db.get(User, username)
    db.add(AuditLog(tenant_id=account.tenant_id if account else "-", actor=username[:64], action="auth.login_failed",
                    resource_type="user", resource_id=username[:64], detail={"request_id": current_request_id.get()}))
    db.commit()


def log_matter_export(db: Session, user: CurrentUser, matter: Matter, count: int, fmt: str = "json") -> None:
    """Ghi audit việc xuất JSON / CSV cả hồ sơ (RFP DAT 04)."""
    _audit(db, user, f"matter.export_{fmt}", "matter", matter.id, {"history_count": count})
    db.commit()


def submit_history(db: Session, user: CurrentUser, item: ResearchHistory) -> ResearchHistory:
    """Gửi thẩm định (RFP Phụ lục A): draft -> under_review, khóa sửa cho tới khi được duyệt / từ chối.
    Không phải bản nháp có nội dung / đã gửi / đã thẩm định / đã có bản mới -> ValueError (409)."""
    if (item.research_result or {}).get("status") != "draft":
        raise ValueError("Chỉ gửi thẩm định được bản nháp có nội dung (lượt hỏi lại / từ chối trả lời không có gì để duyệt)")
    done = db.execute(update(ResearchHistory).where(
        ResearchHistory.id == item.id, ResearchHistory.tenant_id == user.tenant_id,
        ResearchHistory.review_status == ReviewStatus.DRAFT.value,
    ).values(review_status=ReviewStatus.UNDER_REVIEW.value, submitted_by=user.user_id, submitted_at=utcnow())).rowcount
    if not done:
        db.rollback()
        raise ValueError("Chỉ gửi được bản đang là nháp (bản này đã gửi, đã thẩm định hoặc đã có phiên bản mới)")
    _audit(db, user, "history.submit", "research_history", item.id, {"matter_id": str(item.matter_id)})
    db.commit()
    db.refresh(item)
    return item


def withdraw_history(db: Session, user: CurrentUser, item: ResearchHistory) -> ResearchHistory:
    """Người đã gửi rút lại bản đang chờ thẩm định: under_review -> draft, mở khóa sửa.
    Không phải người gửi -> PermissionError (403); đã được duyệt / từ chối / không còn chờ -> ValueError (409)."""
    msg = "Chỉ rút lại được bản đang chờ thẩm định (bản này đã được duyệt, bị từ chối hoặc chưa gửi)"
    if item.review_status != ReviewStatus.UNDER_REVIEW.value:
        raise ValueError(msg)
    if item.submitted_by != user.user_id:
        raise PermissionError("Chỉ người đã gửi thẩm định mới rút lại được")
    done = db.execute(update(ResearchHistory).where(
        ResearchHistory.id == item.id, ResearchHistory.tenant_id == user.tenant_id,
        ResearchHistory.review_status == ReviewStatus.UNDER_REVIEW.value,
    ).values(review_status=ReviewStatus.DRAFT.value, submitted_by=None, submitted_at=None)).rowcount
    if not done:
        db.rollback()
        raise ValueError(msg)
    _audit(db, user, "history.withdraw", "research_history", item.id, {"matter_id": str(item.matter_id)})
    db.commit()
    db.refresh(item)
    return item


def list_review_queue(db: Session, user: CurrentUser, limit: int, offset: int) -> tuple[list[dict], int]:
    """Các bản đang chờ thẩm định trong hồ sơ người thẩm định được giao (hồ sơ chưa lưu trữ), cũ nhất trước.
    Bỏ các bản do chính người đó soạn hoặc gửi."""
    # shortcut: chỉ loại người soạn / gửi của chính bản này; người sửa các phiên bản trước vẫn thấy, bấm duyệt sẽ bị 403
    cond = (_visible(user) & (Matter.status == MatterStatus.ACTIVE.value)
            & (ResearchHistory.review_status == ReviewStatus.UNDER_REVIEW.value)
            & (ResearchHistory.actor != user.user_id)
            & ((ResearchHistory.submitted_by.is_(None)) | (ResearchHistory.submitted_by != user.user_id)))
    base = select(ResearchHistory, Matter).join(Matter, Matter.id == ResearchHistory.matter_id).where(
        cond, ResearchHistory.tenant_id == user.tenant_id)
    total = db.scalar(select(func.count()).select_from(base.subquery()))
    rows = db.execute(base.order_by(ResearchHistory.submitted_at.asc(), ResearchHistory.id).limit(limit).offset(offset)).all()
    return [{"id": h.id, "matter_id": m.id, "matter_title": m.title, "client_name": m.client_name,
             "question": h.question, "answer_version": h.answer_version, "actor": h.actor,
             "submitted_by": h.submitted_by, "submitted_at": h.submitted_at} for h, m in rows], total


def review_history(db: Session, user: CurrentUser, item: ResearchHistory, data: ReviewCreate) -> ResearchHistory:
    """Chuyên gia phê duyệt / từ chối 1 bản đang chờ thẩm định (RFP RES 08). Chỉ một lần; sai điều kiện -> ValueError (409).
    Người tạo / sửa / gửi bất kỳ phiên bản nào trong chuỗi không được tự duyệt -> PermissionError (403)."""
    if (item.research_result or {}).get("status") != "draft":
        raise ValueError("Chỉ thẩm định được bản nháp có nội dung (lượt hỏi lại / từ chối trả lời không có gì để duyệt)")
    authors, cur = set(), item  # nguyên tắc 4 mắt: ai soạn, sửa hoặc gửi bất kỳ phiên bản nào cũng không tự duyệt
    while cur is not None:
        authors |= {cur.actor, cur.submitted_by}
        cur = db.get(ResearchHistory, cur.previous_version_id) if cur.previous_version_id else None
    if user.user_id in authors:
        raise PermissionError("Không được tự phê duyệt bản do chính mình soạn, sửa hoặc gửi; nhờ chuyên gia khác thẩm định")
    if item.review_status == ReviewStatus.DRAFT.value:
        raise ValueError("Bản nháp chưa được chuyên viên gửi thẩm định")
    note = redact_text(data.note).text if data.note else None
    # UPDATE có điều kiện: hai người bấm cùng lúc thì chỉ một người thành công
    done = db.execute(update(ResearchHistory).where(
        ResearchHistory.id == item.id, ResearchHistory.tenant_id == user.tenant_id,
        ResearchHistory.review_status == ReviewStatus.UNDER_REVIEW.value,
    ).values(review_status=data.decision, reviewed_by=user.user_id, reviewed_at=utcnow(), review_note=note)).rowcount
    if not done:
        db.rollback()
        raise ValueError("Lượt tra cứu đã được thẩm định hoặc đã có phiên bản mới thay thế")
    _audit(db, user, "history.review", "research_history", item.id,
           {"matter_id": str(item.matter_id), "decision": data.decision})
    db.commit()
    db.refresh(item)
    return item


class RevisionInvalid(ValueError):
    """Nội dung bản sửa sai cấu trúc hoặc trích nguồn ngoài các nguồn đã được kiểm của bản trước -> 422."""


def revise_history(db: Session, user: CurrentUser, item: ResearchHistory, data: RevisionCreate) -> ResearchHistory:
    """Sửa bản nháp = tạo phiên bản mới (RFP Figure 3). Bản cũ giữ nguyên nội dung, chuyển superseded;
    bản mới luôn về draft nên phải thẩm định lại, kể cả khi bản cũ đã được duyệt.
    Chỉ được trích các nguồn bản trước đã qua guardrails; muốn thêm căn cứ mới thì tra cứu lại.
    Không phải bản nháp có nội dung / đã có bản mới hơn -> ValueError (409)."""
    if (item.research_result or {}).get("status") != "draft":
        raise ValueError("Chỉ sửa được bản nháp có nội dung (lượt hỏi lại / từ chối trả lời thì hãy tra cứu lại)")
    if item.review_status == ReviewStatus.UNDER_REVIEW.value:
        raise ValueError("Bản đang chờ thẩm định nên bị khóa sửa; chờ người thẩm định duyệt hoặc từ chối")
    payload = {"status": "draft", "sections": data.sections, "clarification_questions": [],
               "warnings": item.research_result.get("warnings", [])}  # cảnh báo hệ thống giữ nguyên, người sửa không xóa được
    try:
        result = validate_output(payload, [c["source_id"] for c in item.citations])  # dùng lại kiểm tra của guardrails, có che dữ liệu cá nhân
    except ValueError as exc:
        raise RevisionInvalid(f"Bản sửa không hợp lệ: {exc}") from exc
    # UPDATE có điều kiện: hai người sửa cùng lúc thì chỉ một người thành công, không rẽ nhánh phiên bản
    done = db.execute(update(ResearchHistory).where(
        ResearchHistory.id == item.id, ResearchHistory.tenant_id == user.tenant_id,
        ResearchHistory.review_status.notin_([ReviewStatus.SUPERSEDED.value, ReviewStatus.UNDER_REVIEW.value]),
    ).values(review_status=ReviewStatus.SUPERSEDED.value)).rowcount
    if not done:
        db.rollback()
        raise ValueError("Bản này đã có phiên bản mới hơn, hãy sửa phiên bản mới nhất")
    cited = {pid for entries in result["sections"].values() for entry in entries for pid in entry["citation_ids"]}
    new = ResearchHistory(
        matter_id=item.matter_id, tenant_id=user.tenant_id, actor=user.user_id,
        question=item.question, tax_type=item.tax_type, tax_period=item.tax_period, research_as_of=item.research_as_of,
        material_facts=item.material_facts, clarification_scenario=item.clarification_scenario,
        case_facts=item.case_facts, warnings=item.warnings, research_result=result, provenance=item.provenance,
        answer="\n".join(entry["text"] for entries in result["sections"].values() for entry in entries),  # như guardrails
        citations=[c for c in item.citations if c["source_id"] in cited],
        answer_version=item.answer_version + 1, previous_version_id=item.id,
        revision_note=redact_text(data.note).text,
    )
    db.add(new)
    db.flush()
    _audit(db, user, "history.revise", "research_history", new.id,
           {"matter_id": str(item.matter_id), "previous_id": str(item.id), "version": new.answer_version})
    db.commit()
    db.refresh(new)
    return new
