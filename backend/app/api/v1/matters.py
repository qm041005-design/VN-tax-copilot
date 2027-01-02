"""
app/api/v1/matters.py  –  CÁC ENDPOINT HTTP CỦA HỒ SƠ VỤ VIỆC
=============================================================
Tầng "API": nhận request HTTP -> kiểm tra dữ liệu (nhờ schema) -> gọi service -> trả JSON.
File này KHÔNG chứa logic DB; chỉ "nối dây". Logic nằm ở app/services/matter_service.py.

Mọi route bắt đầu bằng /api/v1/matters (prefix "/api/v1" gắn ở api/v1/__init__.py).

Hai dependency được tiêm vào hầu hết endpoint:
    db   = Depends(get_db)           -> phiên làm việc DB cho request này
    user = Depends(get_current_user) -> ai đang gọi (user_id, tenant_id), lấy từ header
                                        Authorization: Bearer <token> (xem core/security.py). Sai/thiếu -> 401.
Quyền trên hồ sơ: khác tenant -> 404; hồ sơ đã archive chỉ được xem, PATCH / thêm lịch sử -> 409.

Bảng route:
    POST   /matters                 tạo hồ sơ               -> 201
    GET    /matters                 danh sách (lọc/phân trang); mặc định ẩn hồ sơ đã archive
    GET    /matters/{id}            xem chi tiết            -> 404 nếu không có / khác tenant
    PATCH  /matters/{id}            sửa một phần
    DELETE /matters/{id}            archive (xóa mềm)
    POST   /matters/{id}/history    lưu 1 lượt tra cứu      -> 201
    GET    /matters/{id}/history    xem lịch sử tra cứu (header X-Total-Count = tổng số)
    GET    /matters/{id}/history/{history_id}/export   tải báo cáo Word (.docx) của 1 lượt tra cứu
    POST   /matters/{id}/history/{history_id}/review   chuyên gia phê duyệt / từ chối bản nháp (reviewer/admin, không tự duyệt)
    POST   /matters/{id}/history/{history_id}/revisions   sửa bản nháp -> phiên bản mới, bản cũ superseded
    GET    /matters/{id}/export     xuất toàn bộ hồ sơ + lịch sử dạng JSON (RFP DAT 04)
Vai trò auditor chỉ được xem: mọi thao tác ghi -> 403.
"""
import json
import subprocess
import uuid
from datetime import timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_writer
from app.models import MatterStatus, ReviewStatus
from app.core.config import settings
from app.models.base_mixins import utcnow
from app.schemas.matter import (HistoryCreate, HistoryOut, MatterCreate, MatterDetail, MatterList, MatterOut,
                                MatterUpdate, ReviewCreate, RevisionCreate)
from app.services import matter_service as svc
from app.services import source_service
from app.services.export_service import docx_to_pdf, export_research_docx, history_csv
from ai_engine.synthesis.backend_adapter import prepare_backend_export

# tags: gom nhóm các endpoint trên trang Swagger
router = APIRouter(prefix="/matters", tags=["Matters (Hồ sơ vụ việc)"])


def _get_or_404(db: Session, user: CurrentUser, matter_id: uuid.UUID, content: bool = True):
    """Hàm phụ: lấy hồ sơ, không có / tenant khác / chưa được cấp quyền thì ném lỗi 404 tiếng Việt.
    content=False: chỉ thông tin hồ sơ (quản trị xem được để phân công); True: nội dung (lịch sử, file...)."""
    matter = svc.get_matter(db, user, matter_id, content)
    if matter is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy hồ sơ vụ việc")
    return matter


def _get_writable_or_error(db: Session, user: CurrentUser, matter_id: uuid.UUID, content: bool = True):
    """Như _get_or_404, thêm quyền GHI: auditor -> 403; hồ sơ đã archive chỉ được xem, sửa/thêm lịch sử -> 409."""
    require_writer(user)
    matter = _get_or_404(db, user, matter_id, content)
    if matter.status == MatterStatus.ARCHIVED.value:
        raise HTTPException(status.HTTP_409_CONFLICT, "Hồ sơ đã lưu trữ, chỉ được xem")
    return matter


@router.post("", response_model=MatterOut, status_code=status.HTTP_201_CREATED, summary="Tạo hồ sơ vụ việc")
def create_matter(data: MatterCreate, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    # `data` đã được Pydantic kiểm tra hợp lệ trước khi vào đây (sai -> tự trả 422)
    require_writer(user)
    return svc.create_matter(db, user, data)


@router.get("", response_model=MatterList, summary="Danh sách hồ sơ vụ việc")
def list_matters(
    # alias="status": tên tham số trên URL là `status`, đặt tên biến `status_` để khỏi trùng module `status`
    # Không truyền = chỉ hồ sơ "active" (hồ sơ đã archive bị ẩn). all = cả hai loại.
    status_: str | None = Query(default=None, alias="status", pattern="^(active|archived|all)$",
                                description="active (mặc định) | archived | all"),
    q: str | None = Query(default=None, description="Tìm theo tên hồ sơ / khách hàng"),
    limit: int = Query(default=20, ge=1, le=100),   # tối đa 100 dòng/trang để tránh quá tải
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    items, total = svc.list_matters(db, user, status_, q, limit, offset)
    return MatterList(items=items, total=total, limit=limit, offset=offset)


@router.get("/{matter_id}", response_model=MatterDetail, summary="Chi tiết hồ sơ")
def get_matter(matter_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    # matter_id kiểu uuid.UUID: gửi chuỗi không phải UUID -> tự trả 422
    matter = _get_or_404(db, user, matter_id, content=False)
    svc.log_view(db, user, matter, "matter")
    return MatterDetail.model_validate(matter).model_copy(
        update={flag: svc.can_export(db, user, matter, flag) for flag in ("can_export", "can_export_json")})


@router.patch("/{matter_id}", response_model=MatterOut, summary="Cập nhật hồ sơ")
def update_matter(matter_id: uuid.UUID, data: MatterUpdate, db: Session = Depends(get_db),
                  user: CurrentUser = Depends(get_current_user)):
    return svc.update_matter(db, user, _get_writable_or_error(db, user, matter_id, content=False), data)


@router.delete("/{matter_id}", response_model=MatterOut, summary="Lưu trữ (archive) hồ sơ - xóa mềm")
def archive_matter(matter_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    require_writer(user)
    return svc.archive_matter(db, user, _get_or_404(db, user, matter_id, content=False))


@router.post("/{matter_id}/history", response_model=HistoryOut, status_code=status.HTTP_201_CREATED,
             summary="Lưu một lượt tra cứu vào hồ sơ")
def add_history(matter_id: uuid.UUID, data: HistoryCreate, db: Session = Depends(get_db),
                user: CurrentUser = Depends(get_current_user)):
    # Kết quả 6 phần chỉ do POST /research tạo; nhận từ client thì có thể giả bản nháp rồi đem phê duyệt.
    if data.research_result is not None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "research_result chỉ do API /research tạo")
    return svc.add_history(db, user, _get_writable_or_error(db, user, matter_id), data)


@router.get("/{matter_id}/history", summary="Lịch sử tra cứu của hồ sơ")
def list_history(matter_id: uuid.UUID, response: Response, limit: int = Query(default=20, ge=1, le=100),
                 offset: int = Query(default=0, ge=0), db: Session = Depends(get_db),
                 user: CurrentUser = Depends(get_current_user)):
    matter = _get_or_404(db, user, matter_id)
    items, total = svc.list_history(db, user, matter, limit, offset)
    svc.log_view(db, user, matter, "history")
    # Trả mảng thuần cho dễ dùng; tổng số bản ghi đặt ở header để frontend phân trang
    response.headers["X-Total-Count"] = str(total)
    return [HistoryOut.model_validate(i) for i in items]


@router.post("/{matter_id}/history/{history_id}/submit", response_model=HistoryOut,
             summary="Chuyên viên gửi bản nháp để thẩm định (khóa sửa)")
def submit_history(matter_id: uuid.UUID, history_id: uuid.UUID, db: Session = Depends(get_db),
                   user: CurrentUser = Depends(get_current_user)):
    """Không phải chuyên viên -> 403; khác tenant / chưa được giao / sai hồ sơ -> 404;
    hồ sơ lưu trữ, không phải bản nháp có nội dung, đã gửi / thẩm định / có phiên bản mới -> 409."""
    matter = _get_writable_or_error(db, user, matter_id)
    item = svc.get_history(db, user, matter, history_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lượt tra cứu trong hồ sơ")
    try:
        return svc.submit_history(db, user, item)
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@router.post("/{matter_id}/history/{history_id}/withdraw", response_model=HistoryOut,
             summary="Rút lại bản đã gửi thẩm định (về bản nháp, sửa được)")
def withdraw_history(matter_id: uuid.UUID, history_id: uuid.UUID, db: Session = Depends(get_db),
                     user: CurrentUser = Depends(get_current_user)):
    """Không phải chuyên viên hoặc không phải người đã gửi -> 403; khác tenant / chưa được giao / sai hồ sơ -> 404;
    hồ sơ lưu trữ, bản không còn chờ thẩm định (đã duyệt / từ chối / chưa gửi) -> 409."""
    matter = _get_writable_or_error(db, user, matter_id)
    item = svc.get_history(db, user, matter, history_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lượt tra cứu trong hồ sơ")
    try:
        return svc.withdraw_history(db, user, item)
    except PermissionError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@router.post("/{matter_id}/history/{history_id}/review", response_model=HistoryOut,
             summary="Chuyên gia phê duyệt / từ chối bản nháp")
def review_history(matter_id: uuid.UUID, history_id: uuid.UUID, data: ReviewCreate, db: Session = Depends(get_db),
                   user: CurrentUser = Depends(get_current_user)):
    """Không có vai trò reviewer hoặc tự duyệt bản mình soạn / sửa / gửi -> 403; chưa được phân công / khác tenant / sai hồ sơ -> 404;
    hồ sơ lưu trữ, chưa gửi thẩm định, đã thẩm định hoặc đã có phiên bản mới -> 409."""
    if not user.can_review:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ chuyên gia thẩm định (reviewer) được phê duyệt")
    matter = _get_or_404(db, user, matter_id)
    if matter.status == MatterStatus.ARCHIVED.value:
        raise HTTPException(status.HTTP_409_CONFLICT, "Hồ sơ đã lưu trữ, chỉ được xem")
    item = svc.get_history(db, user, matter, history_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lượt tra cứu trong hồ sơ")
    try:
        return svc.review_history(db, user, item, data)
    except PermissionError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@router.post("/{matter_id}/history/{history_id}/revisions", response_model=HistoryOut,
             status_code=status.HTTP_201_CREATED, summary="Sửa bản nháp: tạo phiên bản mới, phải thẩm định lại")
def revise_history(matter_id: uuid.UUID, history_id: uuid.UUID, data: RevisionCreate, db: Session = Depends(get_db),
                   user: CurrentUser = Depends(get_current_user)):
    """auditor -> 403; khác tenant / sai hồ sơ -> 404; hồ sơ lưu trữ, không phải bản nháp có nội dung
    hoặc đã có phiên bản mới hơn -> 409; sai cấu trúc 6 phần / trích nguồn ngoài nguồn đã kiểm của bản trước -> 422."""
    matter = _get_writable_or_error(db, user, matter_id)
    item = svc.get_history(db, user, matter, history_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lượt tra cứu trong hồ sơ")
    try:
        return svc.revise_history(db, user, item, data)
    except svc.RevisionInvalid as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


VN_TIME = timezone(timedelta(hours=7))  # Việt Nam không có giờ mùa hè


def _vn_time(value) -> str:
    return value.astimezone(VN_TIME).strftime("%d/%m/%Y %H:%M") + " (giờ Việt Nam)"


DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@router.get("/{matter_id}/history/{history_id}/export", summary="Xuất báo cáo Word hoặc PDF cho một lượt tra cứu",
            response_class=Response, responses={200: {"content": {DOCX_MEDIA_TYPE: {}}}})
def export_history_docx(matter_id: uuid.UUID, history_id: uuid.UUID,
                        format: Literal["docx", "pdf"] = Query("docx", description="docx = Word, pdf = PDF"),
                        channel: str = Query("tai_ve", max_length=32, description="tai_ve = đọc nội bộ; email... = gửi ra ngoài"),
                        recipient: str | None = Query(None, max_length=200, description="Bắt buộc khi gửi ra ngoài"),
                        db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    """
    Kiểm tra quyền TRƯỚC khi xuất: chưa có quyền đọc / khác tenant / sai hồ sơ -> 404; đọc được nhưng chưa được cấp
    quyền xuất báo cáo trên hồ sơ này -> 403 (Q11). Bản chưa duyệt chỉ tải Word nội bộ: nháp/chờ duyệt đóng dấu
    "DỰ THẢO", bản bị từ chối ghi "ĐÃ BỊ TỪ CHỐI", chân trang ghi không gửi khách hàng. PDF và gửi ra ngoài chỉ cho
    bản đã duyệt (Q11, Q12 v1.2, KT22).
    Dùng module của Quân: prepare_backend_export (đối chiếu kết quả 6 phần với nguyên văn nguồn)
    -> export_research_docx. Lượt tra cứu chưa có kết quả 6 phần (lưu trước tính năng này) -> 409.
    """
    matter = _get_or_404(db, user, matter_id)
    if not svc.can_export(db, user, matter, "can_export"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chưa được cấp quyền xuất báo cáo cho hồ sơ này")
    item = svc.get_history(db, user, matter, history_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lượt tra cứu trong hồ sơ")
    if not item.research_result:
        raise HTTPException(status.HTTP_409_CONFLICT, "Lượt tra cứu chưa có kết quả 6 phần, hãy tra cứu lại để xuất")
    if format == "pdf" and item.review_status != ReviewStatus.APPROVED.value:  # Q11 v1.2: PDF chỉ là bản chính thức
        raise HTTPException(status.HTTP_409_CONFLICT, "Bản chưa duyệt chỉ tải Word nội bộ, chưa xuất PDF được")
    recipient = recipient.strip().lower() if recipient else None
    if channel not in {c.strip() for c in settings.export_channels.split(",") if c.strip()}:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Kênh xuất không nằm trong danh sách được phép")
    if channel != "tai_ve":  # gửi ra ngoài (KT09, Q12): chỉ bản đã duyệt, đúng người nhận của hồ sơ
        if item.review_status != ReviewStatus.APPROVED.value:
            raise HTTPException(status.HTTP_409_CONFLICT, "Chỉ bản đã được chuyên gia duyệt mới được gửi ra ngoài")
        if recipient not in (matter.allowed_recipients or []):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Người nhận không nằm trong danh sách được phép của hồ sơ")
    chunks = [source_service.get_chunk(db, int(c["source_id"])) for c in item.citations]
    if any(c is None for c in chunks):
        raise HTTPException(status.HTTP_409_CONFLICT, "Nguồn luật được trích dẫn không còn trong kho")
    history = HistoryOut.model_validate(item).model_dump(mode="json")
    response = {"history": history, "sources": history["citations"], "research_result": item.research_result}
    details = [source_service.to_detail(c).model_dump(mode="json") for c in chunks]
    try:
        result, sources = prepare_backend_export(response, details, matter_id=str(matter.id))
        info = [(label, value) for label, value in [
            ("Hồ sơ", f"{matter.title} - {matter.client_name}"), ("Câu hỏi", item.question),
            ("Sắc thuế", item.tax_type or "Không giới hạn"), ("Kỳ tính thuế", item.tax_period or "Không ghi"),
            ("Tình tiết", item.material_facts),
            ("Người tra cứu" if item.answer_version == 1 else "Người sửa", item.actor),
            ("Thời điểm tra cứu" if item.answer_version == 1 else "Thời điểm sửa", _vn_time(item.created_at)),
            ("Phiên bản", str(item.answer_version)), ("Lý do sửa", item.revision_note)] if value]
        review = {"status": item.review_status, "by": item.reviewed_by or "",
                  "at": _vn_time(item.reviewed_at) if item.reviewed_at else "", "note": item.review_note}
        content = export_research_docx(result, sources, info=info, review=review)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Không xuất được báo cáo: {exc}") from exc
    media = DOCX_MEDIA_TYPE
    if format == "pdf":
        try:
            content = docx_to_pdf(content)
        except (OSError, subprocess.SubprocessError) as exc:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Đổi sang PDF bị lỗi, thử lại hoặc tải Word") from exc
        if content is None:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Máy chủ chưa cài LibreOffice nên chưa xuất được PDF")
        media = "application/pdf"
    svc.log_export(db, user, item, format, channel, recipient)
    return Response(content, media_type=media,
                    headers={"Content-Disposition": f'attachment; filename="bao-cao-{history_id}.{format}"'})


EXPORT_LIMIT = 1000  # shortcut: xuất tối đa 1.000 lượt/hồ sơ trong 1 file, hồ sơ lớn hơn thì cần xuất theo trang


@router.get("/{matter_id}/export", summary="Xuất hồ sơ và toàn bộ lịch sử tra cứu dạng JSON hoặc CSV")
def export_matter_json(matter_id: uuid.UUID,
                       format: Literal["json", "csv"] = Query("json", description="json = đủ dữ liệu, csv = mở bằng Excel"),
                       db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    """RFP DAT 04: xuất dữ liệu được phép ở dạng JSON có cấu trúc. Chưa có quyền đọc / khác tenant -> 404; chưa được
    cấp riêng quyền xuất JSON (quyền xuất báo cáo không bao gồm JSON, Q11b) -> 403; có ghi audit."""
    matter = _get_or_404(db, user, matter_id)
    if not svc.can_export(db, user, matter, "can_export_json"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chưa được cấp quyền xuất JSON cho hồ sơ này")
    items, total = svc.list_history(db, user, matter, EXPORT_LIMIT, 0)
    svc.log_matter_export(db, user, matter, len(items), format)
    if format == "csv":
        rows = [HistoryOut.model_validate(i).model_dump(mode="json") for i in items]
        return Response(history_csv(rows), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="ho-so-{matter_id}.csv"'})
    body = {"format": "vntax-matter-export/1", "exported_by": user.user_id,
            "exported_at": utcnow().isoformat(), "history_total": total, "history_truncated": total > len(items),
            "matter": MatterOut.model_validate(matter).model_dump(mode="json"),
            "history": [HistoryOut.model_validate(i).model_dump(mode="json") for i in items]}
    return Response(json.dumps(body, ensure_ascii=False), media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="ho-so-{matter_id}.json"'})
