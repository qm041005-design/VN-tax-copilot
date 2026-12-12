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
    POST   /matters/{id}/history/{history_id}/review   chuyên gia phê duyệt / từ chối bản nháp
"""
import uuid
from datetime import timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.models import MatterStatus
from app.schemas.matter import (HistoryCreate, HistoryOut, MatterCreate, MatterList, MatterOut,
                                MatterUpdate, ReviewCreate)
from app.services import matter_service as svc
from app.services import source_service
from app.services.export_service import export_research_docx
from ai_engine.synthesis.backend_adapter import prepare_backend_export

# tags: gom nhóm các endpoint trên trang Swagger
router = APIRouter(prefix="/matters", tags=["Matters (Hồ sơ vụ việc)"])


def _get_or_404(db: Session, user: CurrentUser, matter_id: uuid.UUID):
    """Hàm phụ: lấy hồ sơ, không có (hoặc thuộc tenant khác) thì ném lỗi 404 tiếng Việt."""
    matter = svc.get_matter(db, user, matter_id)
    if matter is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy hồ sơ vụ việc")
    return matter


def _get_writable_or_error(db: Session, user: CurrentUser, matter_id: uuid.UUID):
    """Như _get_or_404, thêm quyền GHI: hồ sơ đã archive chỉ được xem, sửa/thêm lịch sử -> 409."""
    matter = _get_or_404(db, user, matter_id)
    if matter.status == MatterStatus.ARCHIVED.value:
        raise HTTPException(status.HTTP_409_CONFLICT, "Hồ sơ đã lưu trữ, chỉ được xem")
    return matter


@router.post("", response_model=MatterOut, status_code=status.HTTP_201_CREATED, summary="Tạo hồ sơ vụ việc")
def create_matter(data: MatterCreate, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    # `data` đã được Pydantic kiểm tra hợp lệ trước khi vào đây (sai -> tự trả 422)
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


@router.get("/{matter_id}", response_model=MatterOut, summary="Chi tiết hồ sơ")
def get_matter(matter_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    # matter_id kiểu uuid.UUID: gửi chuỗi không phải UUID -> tự trả 422
    return _get_or_404(db, user, matter_id)


@router.patch("/{matter_id}", response_model=MatterOut, summary="Cập nhật hồ sơ")
def update_matter(matter_id: uuid.UUID, data: MatterUpdate, db: Session = Depends(get_db),
                  user: CurrentUser = Depends(get_current_user)):
    return svc.update_matter(db, user, _get_writable_or_error(db, user, matter_id), data)


@router.delete("/{matter_id}", response_model=MatterOut, summary="Lưu trữ (archive) hồ sơ - xóa mềm")
def archive_matter(matter_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    return svc.archive_matter(db, user, _get_or_404(db, user, matter_id))


@router.post("/{matter_id}/history", response_model=HistoryOut, status_code=status.HTTP_201_CREATED,
             summary="Lưu một lượt tra cứu vào hồ sơ")
def add_history(matter_id: uuid.UUID, data: HistoryCreate, db: Session = Depends(get_db),
                user: CurrentUser = Depends(get_current_user)):
    return svc.add_history(db, user, _get_writable_or_error(db, user, matter_id), data)


@router.get("/{matter_id}/history", summary="Lịch sử tra cứu của hồ sơ")
def list_history(matter_id: uuid.UUID, response: Response, limit: int = Query(default=20, ge=1, le=100),
                 offset: int = Query(default=0, ge=0), db: Session = Depends(get_db),
                 user: CurrentUser = Depends(get_current_user)):
    items, total = svc.list_history(db, user, _get_or_404(db, user, matter_id), limit, offset)
    # Trả mảng thuần cho dễ dùng; tổng số bản ghi đặt ở header để frontend phân trang
    response.headers["X-Total-Count"] = str(total)
    return [HistoryOut.model_validate(i) for i in items]


@router.post("/{matter_id}/history/{history_id}/review", response_model=HistoryOut,
             summary="Chuyên gia phê duyệt / từ chối bản nháp")
def review_history(matter_id: uuid.UUID, history_id: uuid.UUID, data: ReviewCreate, db: Session = Depends(get_db),
                   user: CurrentUser = Depends(get_current_user)):
    """Khác tenant / sai hồ sơ -> 404; hồ sơ lưu trữ, không phải bản nháp hoặc đã thẩm định -> 409."""
    matter = _get_writable_or_error(db, user, matter_id)
    item = svc.get_history(db, user, matter, history_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lượt tra cứu trong hồ sơ")
    try:
        return svc.review_history(db, user, item, data)
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


VN_TIME = timezone(timedelta(hours=7))  # Việt Nam không có giờ mùa hè


def _vn_time(value) -> str:
    return value.astimezone(VN_TIME).strftime("%d/%m/%Y %H:%M") + " (giờ Việt Nam)"


DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@router.get("/{matter_id}/history/{history_id}/export", summary="Xuất báo cáo Word cho một lượt tra cứu",
            response_class=Response, responses={200: {"content": {DOCX_MEDIA_TYPE: {}}}})
def export_history_docx(matter_id: uuid.UUID, history_id: uuid.UUID, db: Session = Depends(get_db),
                        user: CurrentUser = Depends(get_current_user)):
    """
    Kiểm tra quyền TRƯỚC khi xuất: hồ sơ khác tenant / lượt tra cứu không thuộc hồ sơ -> 404.
    Dùng module của Quân: prepare_backend_export (đối chiếu kết quả 6 phần với nguyên văn nguồn)
    -> export_research_docx. Lượt tra cứu chưa có kết quả 6 phần (lưu trước tính năng này) -> 409.
    """
    matter = _get_or_404(db, user, matter_id)
    item = svc.get_history(db, user, matter, history_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lượt tra cứu trong hồ sơ")
    if not item.research_result:
        raise HTTPException(status.HTTP_409_CONFLICT, "Lượt tra cứu chưa có kết quả 6 phần, hãy tra cứu lại để xuất")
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
            ("Tình tiết", item.material_facts), ("Người tra cứu", item.actor),
            ("Thời điểm tra cứu", _vn_time(item.created_at))] if value]
        review = {"status": item.review_status, "by": item.reviewed_by or "",
                  "at": _vn_time(item.reviewed_at) if item.reviewed_at else "", "note": item.review_note}
        content = export_research_docx(result, sources, info=info, review=review)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Không xuất được báo cáo: {exc}") from exc
    svc.log_export(db, user, item)
    return Response(content, media_type=DOCX_MEDIA_TYPE,
                    headers={"Content-Disposition": f'attachment; filename="bao-cao-{history_id}.docx"'})
