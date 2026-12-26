"""
app/api/v1/workspace.py  –  LƯU TÌM KIẾM VÀ GHI CHÚ TRONG HỒ SƠ (RFP RES 08)
=============================================================================
Lưu tìm kiếm: chuyên viên có quyền ghi hồ sơ. Chạy lại = frontend điền query vào form rồi gọi POST /research.
Ghi chú: chuyên viên và người thẩm định đọc được hồ sơ thì ghi được; chỉ tác giả xóa ghi chú của mình.
Kiểm toán, quản trị (đã được cấp quyền đọc) chỉ xem.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.v1.matters import _get_or_404, _get_writable_or_error
from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.schemas.workspace import AnnotationCreate, AnnotationOut, SavedSearchCreate, SavedSearchOut
from app.services import matter_service as svc
from app.services import workspace_service as ws

router = APIRouter(prefix="/matters", tags=["Workspace (Lưu tìm kiếm, ghi chú)"])


def _history_or_404(db: Session, user: CurrentUser, matter_id: uuid.UUID, history_id: uuid.UUID):
    item = svc.get_history(db, user, _get_or_404(db, user, matter_id), history_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lượt tra cứu trong hồ sơ")
    return item


@router.get("/{matter_id}/saved-searches", response_model=list[SavedSearchOut], summary="Các tìm kiếm đã lưu")
def list_searches(matter_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    return ws.list_searches(db, _get_or_404(db, user, matter_id))


@router.post("/{matter_id}/saved-searches", response_model=SavedSearchOut, status_code=status.HTTP_201_CREATED,
             summary="Lưu một tìm kiếm để chạy lại")
def save_search(matter_id: uuid.UUID, data: SavedSearchCreate, db: Session = Depends(get_db),
                user: CurrentUser = Depends(get_current_user)):
    return ws.save_search(db, user, _get_writable_or_error(db, user, matter_id), data)


@router.delete("/{matter_id}/saved-searches/{search_id}", status_code=status.HTTP_204_NO_CONTENT,
               summary="Xóa tìm kiếm đã lưu")
def delete_search(matter_id: uuid.UUID, search_id: uuid.UUID, db: Session = Depends(get_db),
                  user: CurrentUser = Depends(get_current_user)):
    if not ws.delete_search(db, user, _get_writable_or_error(db, user, matter_id), search_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy tìm kiếm đã lưu")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{matter_id}/history/{history_id}/notes", response_model=list[AnnotationOut], summary="Ghi chú của lượt tra cứu")
def list_notes(matter_id: uuid.UUID, history_id: uuid.UUID, db: Session = Depends(get_db),
               user: CurrentUser = Depends(get_current_user)):
    return ws.list_notes(db, _history_or_404(db, user, matter_id, history_id))


@router.post("/{matter_id}/history/{history_id}/notes", response_model=AnnotationOut,
             status_code=status.HTTP_201_CREATED, summary="Thêm ghi chú (chuyên viên, người thẩm định)")
def add_note(matter_id: uuid.UUID, history_id: uuid.UUID, data: AnnotationCreate, db: Session = Depends(get_db),
             user: CurrentUser = Depends(get_current_user)):
    if not (user.can_write or user.can_review):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ chuyên viên và người thẩm định được ghi chú")
    return ws.add_note(db, user, _history_or_404(db, user, matter_id, history_id), data)


@router.delete("/{matter_id}/history/{history_id}/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT,
               summary="Xóa ghi chú của chính mình")
def delete_note(matter_id: uuid.UUID, history_id: uuid.UUID, note_id: uuid.UUID, db: Session = Depends(get_db),
                user: CurrentUser = Depends(get_current_user)):
    note = ws.delete_note(db, user, _history_or_404(db, user, matter_id, history_id), note_id)
    if note is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy ghi chú")
    if note.author != user.user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ người viết được xóa ghi chú")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
