"""
app/api/v1/documents.py  –  TÀI LIỆU KHÁCH HÀNG THEO HỒ SƠ (SCRUM-72)
====================================================================
    POST   /matters/{id}/documents                 tải lên 1 tệp PDF / DOCX (multipart, trường "file")
    GET    /matters/{id}/documents                 danh sách
    GET    /matters/{id}/documents/search?q=       tìm trong tài liệu của đúng hồ sơ này
    GET    /matters/{id}/documents/{document_id}   tải tệp gốc về
    DELETE /matters/{id}/documents/{document_id}   xóa hẳn
Quyền theo hồ sơ như lịch sử tra cứu: đọc được hồ sơ thì xem được (Q03), chuyên viên có quyền viết mới tải lên (Q04).
"""
import uuid
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session
from starlette.datastructures import UploadFile

from app.api.v1.matters import _get_or_404, _get_writable_or_error
from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_writer
from app.schemas.workspace import DocumentHit, DocumentOut
from app.services import document_service as docs

router = APIRouter(prefix="/matters/{matter_id}/documents", tags=["Documents (Tài liệu khách hàng)"])

_FORM = {"requestBody": {"required": True, "content": {"multipart/form-data": {"schema": {
    "type": "object", "required": ["file"], "properties": {"file": {"type": "string", "format": "binary"}}}}}}}
_TOO_BIG = f"Tệp vượt quá {docs.MAX_BYTES // 1024 // 1024} MB"


async def _uploaded(request: Request, user: CurrentUser = Depends(get_current_user)) -> tuple[str, bytes]:
    """Đọc tệp gửi lên. Không khai UploadFile ở endpoint vì FastAPI sẽ nhận hết tệp trước khi kiểm token và dung lượng."""
    require_writer(user)
    length = request.headers.get("content-length", "")
    if not length.isdigit():
        raise HTTPException(status.HTTP_411_LENGTH_REQUIRED, "Thiếu Content-Length")
    if int(length) > docs.MAX_BYTES + 10_000:  # chừa phần đầu multipart
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, _TOO_BIG)
    async with request.form(max_files=1, max_fields=1) as form:
        file = form.get("file")
        if not isinstance(file, UploadFile):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, 'Thiếu tệp ở trường "file"')
        return docs.clean_name(file.filename), await file.read()


def _document_or_404(db: Session, matter, document_id: uuid.UUID):
    doc = docs.get(db, matter, document_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy tài liệu trong hồ sơ")
    return doc


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED, openapi_extra=_FORM,
             summary="Tải lên tài liệu khách hàng (PDF, DOCX, tối đa 10 MB)")
def upload_document(matter_id: uuid.UUID, uploaded: tuple[str, bytes] = Depends(_uploaded),
                    db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    """Không phải chuyên viên -> 403; hồ sơ lưu trữ hoặc đủ 50 tệp -> 409; quá 10 MB -> 413; không phải PDF / DOCX -> 415;
    tệp rỗng, hỏng, sai loại, có mật khẩu hoặc macro -> 422. Bị từ chối thì không lưu gì."""
    matter = _get_writable_or_error(db, user, matter_id)
    filename, content = uploaded
    kind = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if kind not in docs.MEDIA_TYPES:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Chỉ nhận tệp PDF hoặc DOCX")
    if len(content) > docs.MAX_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, _TOO_BIG)
    try:
        return docs.save(db, user, matter, filename, kind, content)
    except docs.DocumentInvalid as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@router.get("", response_model=list[DocumentOut], summary="Danh sách tài liệu của hồ sơ")
def list_documents(matter_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    return docs.list_documents(db, _get_or_404(db, user, matter_id))


@router.get("/search", response_model=list[DocumentHit], summary="Tìm trong tài liệu của hồ sơ")
def search_documents(matter_id: uuid.UUID, q: str = Query(min_length=2, max_length=500),
                     limit: int = Query(default=5, ge=1, le=20), db: Session = Depends(get_db),
                     user: CurrentUser = Depends(get_current_user)):
    return docs.search(db, user, _get_or_404(db, user, matter_id), q, limit)


@router.get("/{document_id}", summary="Tải tệp gốc", response_class=Response)
def download_document(matter_id: uuid.UUID, document_id: uuid.UUID, db: Session = Depends(get_db),
                      user: CurrentUser = Depends(get_current_user)):
    doc = _document_or_404(db, _get_or_404(db, user, matter_id), document_id)
    name, media = quote(doc.filename), docs.MEDIA_TYPES[doc.kind]
    # attachment + nosniff: trình duyệt không tự mở tệp của khách trong trang của hệ thống
    return Response(docs.read(db, user, doc), media_type=media,
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{name}",
                             "X-Content-Type-Options": "nosniff"})


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Xóa hẳn tài liệu")
def delete_document(matter_id: uuid.UUID, document_id: uuid.UUID, db: Session = Depends(get_db),
                    user: CurrentUser = Depends(get_current_user)):
    """Chỉ người tải lên hoặc người tạo hồ sơ -> khác 403; hồ sơ lưu trữ hoặc đang giữ theo yêu cầu pháp lý -> 409."""
    matter = _get_writable_or_error(db, user, matter_id)
    doc = _document_or_404(db, matter, document_id)
    if user.user_id not in (doc.uploaded_by, matter.created_by):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ người tải lên hoặc người tạo hồ sơ được xóa tài liệu")
    if matter.legal_hold:
        raise HTTPException(status.HTTP_409_CONFLICT, "Hồ sơ đang được giữ theo yêu cầu pháp lý, không được xóa tài liệu")
    docs.delete(db, user, doc)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
