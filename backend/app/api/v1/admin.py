"""
app/api/v1/admin.py  –  TRANG QUẢN TRỊ (SCRUM-55, RFP SEC 01 / SEC 04)
=====================================================================
Chỉ vai trò admin:
    GET    /admin/users                              danh sách nhân viên
    POST   /admin/users                              thêm tài khoản (mật khẩu tạm)
    PATCH  /admin/users/{user_id}                    đổi tên / vai trò / khóa-mở / đặt lại mật khẩu
    GET    /admin/matters/{id}/access                ai được cấp quyền hồ sơ
    PUT    /admin/matters/{id}/access/{user_id}      cấp quyền xem / phân công thẩm định
    DELETE /admin/matters/{id}/access/{user_id}      thu hồi
Admin hoặc kiểm toán:
    GET    /audit                                    nhật ký hoạt động (kiểm toán: bắt buộc matter_id, chỉ hồ sơ được cấp)
    GET    /audit/verify                             kiểm tra nhật ký có bị sửa / xóa dòng không (chuỗi hash)
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_admin
from app.schemas.admin import AccessGrant, AccessOut, AuditOut, LegalHold, UserCreate, UserOut, UserUpdate
from app.schemas.matter import MatterOut
from app.services import admin_service as adm
from app.services import matter_service as svc

router = APIRouter(tags=["Admin (Quản trị)"])


def _admin(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    require_admin(user)
    return user


def _user_or_404(db: Session, admin: CurrentUser, user_id: str):
    user = adm.get_user(db, admin, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy tài khoản")
    return user


def _matter_or_404(db: Session, user: CurrentUser, matter_id: uuid.UUID):
    matter = svc.get_matter(db, user, matter_id, content=False)  # quản trị phân công / xem log không cần đọc nội dung
    if matter is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy hồ sơ")
    return matter


@router.get("/admin/users", response_model=list[UserOut], summary="Danh sách nhân viên")
def list_users(db: Session = Depends(get_db), admin: CurrentUser = Depends(_admin)):
    return adm.list_users(db, admin)


@router.post("/admin/users", response_model=UserOut, status_code=status.HTTP_201_CREATED, summary="Thêm tài khoản")
def create_user(data: UserCreate, db: Session = Depends(get_db), admin: CurrentUser = Depends(_admin)):
    try:
        return adm.create_user(db, admin, data)
    except ValueError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e))


@router.patch("/admin/users/{user_id}", response_model=UserOut,
              summary="Đổi vai trò, khóa/mở khóa, đặt lại mật khẩu")
def update_user(user_id: str, data: UserUpdate, db: Session = Depends(get_db), admin: CurrentUser = Depends(_admin)):
    try:
        return adm.update_user(db, admin, _user_or_404(db, admin, user_id), data)
    except ValueError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e))


@router.get("/admin/matters/{matter_id}/access", response_model=list[AccessOut], summary="Ai được cấp quyền hồ sơ")
def list_access(matter_id: uuid.UUID, db: Session = Depends(get_db), admin: CurrentUser = Depends(_admin)):
    return adm.list_access(db, _matter_or_404(db, admin, matter_id))


@router.put("/admin/matters/{matter_id}/access/{user_id}", response_model=AccessOut,
            summary="Cấp quyền đọc hồ sơ / phân công, kèm quyền xuất báo cáo và xuất JSON")
def grant_access(matter_id: uuid.UUID, user_id: str, data: AccessGrant | None = None, db: Session = Depends(get_db),
                 admin: CurrentUser = Depends(_admin)):
    matter = _matter_or_404(db, admin, matter_id)
    try:
        return adm.grant_access(db, admin, matter, _user_or_404(db, admin, user_id), data)
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@router.delete("/admin/matters/{matter_id}/access/{user_id}", status_code=status.HTTP_204_NO_CONTENT,
               summary="Thu hồi quyền hồ sơ")
def revoke_access(matter_id: uuid.UUID, user_id: str, db: Session = Depends(get_db),
                  admin: CurrentUser = Depends(_admin)):
    if not adm.revoke_access(db, admin, _matter_or_404(db, admin, matter_id), user_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Người này chưa được cấp quyền hồ sơ")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/admin/matters/{matter_id}/legal-hold", response_model=MatterOut,
            summary="Bật / tắt giữ hồ sơ theo yêu cầu pháp lý (không được xóa)")
def set_legal_hold(matter_id: uuid.UUID, data: LegalHold, db: Session = Depends(get_db),
                   admin: CurrentUser = Depends(_admin)):
    return adm.set_legal_hold(db, admin, _matter_or_404(db, admin, matter_id), data.hold)


@router.delete("/admin/matters/{matter_id}", summary="Xóa hẳn hồ sơ đã lưu trữ (RFP DAT 05)")
def purge_matter(matter_id: uuid.UUID, db: Session = Depends(get_db), admin: CurrentUser = Depends(_admin)):
    """Xóa hồ sơ + lịch sử, ghi chú, tìm kiếm đã lưu, quyền hồ sơ. Không hoàn tác được; nhật ký vẫn giữ.
    Hồ sơ chưa lưu trữ hoặc đang giữ theo yêu cầu pháp lý -> 409."""
    try:
        return {"deleted": adm.purge_matter(db, admin, _matter_or_404(db, admin, matter_id))}
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@router.get("/audit/verify", summary="Kiểm tra nhật ký có bị sửa hay xóa dòng (quản trị, kiểm toán)")
def verify_audit(db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    """{"ok", "checked": số dòng đã kiểm, "broken_at": id dòng hỏng đầu tiên, "reason"}."""
    if not user.is_admin and "auditor" not in user.roles:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ quản trị và kiểm toán được kiểm tra nhật ký")
    return adm.verify_audit(db, user.tenant_id)


@router.get("/audit", response_model=list[AuditOut], summary="Nhật ký hoạt động (quản trị, kiểm toán)")
def list_audit(response: Response, matter_id: uuid.UUID | None = None, action: str | None = Query(None, max_length=64),
               actor: str | None = Query(None, max_length=64), limit: int = Query(50, ge=1, le=200),
               offset: int = Query(0, ge=0), db: Session = Depends(get_db),
               user: CurrentUser = Depends(get_current_user)):
    """Quản trị: nhật ký quản trị của tổ chức (đăng nhập, tài khoản, cấp quyền). Kiểm toán: nhật ký nghiệp vụ của hồ sơ
    được cấp quyền (bắt buộc matter_id). Tổng số ở header X-Total-Count."""
    if not user.is_admin and "auditor" not in user.roles:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ quản trị và kiểm toán được xem nhật ký")
    if not user.is_admin and matter_id is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Kiểm toán chỉ xem nhật ký của hồ sơ được cấp quyền (truyền matter_id)")
    as_auditor = "auditor" in user.roles and matter_id is not None
    matter = (svc.get_matter(db, user, matter_id) if as_auditor else _matter_or_404(db, user, matter_id)) if matter_id else None
    if matter is None and matter_id is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy hồ sơ vụ việc")
    items, total = adm.list_audit(db, user, matter, action, actor, limit, offset, admin_only=not as_auditor)
    response.headers["X-Total-Count"] = str(total)
    return items
