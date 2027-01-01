"""
app/services/admin_service.py  –  QUẢN TRỊ TÀI KHOẢN, QUYỀN HỒ SƠ, NHẬT KÝ (SCRUM-55, RFP SEC 01 / SEC 04)
==========================================================================================================
Mọi thay đổi tài khoản và quyền đều ghi audit (user.create, user.update, access.grant, access.revoke).
Không bao giờ ghi mật khẩu vào log, chỉ ghi "đã đặt lại mật khẩu".
"""
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.core.security import CurrentUser, hash_password
from app.models import (Annotation, AuditLog, Matter, MatterAccess, MatterDocument, MatterStatus, ResearchHistory, SavedSearch,
                        User)
from app.models.audit import audit_digest
from app.schemas.admin import AccessGrant, UserCreate, UserUpdate
from app.services.matter_service import _audit


def list_users(db: Session, admin: CurrentUser) -> list[User]:
    return list(db.scalars(select(User).where(User.tenant_id == admin.tenant_id).order_by(User.user_id)))


def get_user(db: Session, admin: CurrentUser, user_id: str) -> User | None:
    user = db.get(User, user_id)
    return user if user is not None and user.tenant_id == admin.tenant_id else None


def create_user(db: Session, admin: CurrentUser, data: UserCreate) -> User:
    """Tên đăng nhập đã có -> ValueError (409). Tài khoản mới thuộc tổ chức của quản trị."""
    if db.get(User, data.user_id) is not None:
        raise ValueError("Tên đăng nhập đã tồn tại")
    user = User(user_id=data.user_id, tenant_id=admin.tenant_id, display_name=data.display_name,
                roles=",".join(data.roles), password_hash=hash_password(data.password))
    db.add(user)
    _audit(db, admin, "user.create", "user", user.user_id, {"roles": data.roles})
    db.commit()
    db.refresh(user)
    return user


def update_user(db: Session, admin: CurrentUser, user: User, data: UserUpdate) -> User:
    """Đổi tên hiển thị / vai trò / khóa-mở / đặt lại mật khẩu. Có hiệu lực ngay ở request sau của người đó.
    Quản trị không tự khóa mình, không tự đổi vai trò của mình (không tự nâng quyền, không làm tổ chức mất quản trị)
    -> ValueError (409)."""
    changes = data.model_dump(exclude_unset=True)
    if user.user_id == admin.user_id and (changes.get("is_active") is False or (
            changes.get("roles") is not None and set(changes["roles"]) != set(user.roles.split(",")))):
        raise ValueError("Không tự khóa hoặc tự đổi vai trò của chính mình; nhờ quản trị viên khác")
    detail = {}
    if changes.get("roles") is not None and ",".join(changes["roles"]) != user.roles:
        detail["roles"] = {"before": user.roles.split(","), "after": changes["roles"]}
        user.roles = ",".join(changes["roles"])
    if changes.get("is_active") is not None and changes["is_active"] != user.is_active:
        detail["is_active"] = changes["is_active"]
        user.is_active = changes["is_active"]
    if changes.get("display_name") is not None and changes["display_name"] != user.display_name:
        detail["display_name"] = changes["display_name"]
        user.display_name = changes["display_name"]
    if changes.get("password"):
        detail["password_reset"] = True  # chỉ ghi là có đặt lại, không ghi mật khẩu
        user.password_hash = hash_password(changes["password"])
    if detail:
        _audit(db, admin, "user.update", "user", user.user_id, detail)
        db.commit()
        db.refresh(user)
    return user


def list_access(db: Session, matter: Matter) -> list[MatterAccess]:
    return list(db.scalars(select(MatterAccess).where(MatterAccess.matter_id == matter.id)
                           .order_by(MatterAccess.created_at)))


FLAGS = ("can_export", "can_export_json")


def grant_access(db: Session, admin: CurrentUser, matter: Matter, user: User,
                 data: AccessGrant | None = None) -> MatterAccess:
    """Cấp quyền đọc hồ sơ / phân công, kèm quyền xuất báo cáo, xuất JSON tách riêng (Q15). Cấp lại để đổi cờ xuất;
    không đổi gì thì không ghi thêm log. Không tự cấp cho mình -> ValueError. Quản trị được cấp quyền đọc cho
    quản trị khác (KT17, KT21), nhưng vẫn không sửa hay duyệt được vì thiếu vai trò chuyên viên / thẩm định."""
    if user.user_id == admin.user_id:
        raise ValueError("Không tự cấp quyền hồ sơ cho chính mình; nhờ quản trị viên khác")
    wanted = (data or AccessGrant()).model_dump(exclude_none=True)
    row = db.get(MatterAccess, (matter.id, user.user_id))
    if row is None:
        row = MatterAccess(matter_id=matter.id, user_id=user.user_id, tenant_id=admin.tenant_id,
                           granted_by=admin.user_id, **{f: wanted.get(f, False) for f in FLAGS})
        db.add(row)
        _audit(db, admin, "access.grant", "matter", matter.id,
               {"user_id": user.user_id, **{f: getattr(row, f) for f in FLAGS}})
    else:
        changed = {f: {"before": getattr(row, f), "after": v} for f, v in wanted.items() if getattr(row, f) != v}
        if not changed:
            return row
        for f, v in changed.items():
            setattr(row, f, v["after"])
        _audit(db, admin, "access.grant", "matter", matter.id, {"user_id": user.user_id, **changed})
    db.commit()
    db.refresh(row)
    return row


def revoke_access(db: Session, admin: CurrentUser, matter: Matter, user_id: str) -> bool:
    row = db.get(MatterAccess, (matter.id, user_id))
    if row is None:
        return False
    db.delete(row)
    _audit(db, admin, "access.revoke", "matter", matter.id, {"user_id": user_id})
    db.commit()
    return True


def set_legal_hold(db: Session, admin: CurrentUser, matter: Matter, hold: bool) -> Matter:
    if matter.legal_hold != hold:
        matter.legal_hold = hold
        _audit(db, admin, "matter.legal_hold", "matter", matter.id, {"hold": hold})
        db.commit()
        db.refresh(matter)
    return matter


def purge_matter(db: Session, actor: CurrentUser, matter: Matter) -> dict:
    """RFP DAT 05: xóa hẳn hồ sơ đã lưu trữ cùng lịch sử, ghi chú, tìm kiếm đã lưu, tài liệu khách, quyền hồ sơ.
    Chưa lưu trữ hoặc đang giữ theo yêu cầu pháp lý -> ValueError. Nhật ký kiểm toán được giữ lại, có thêm dòng
    matter.purge ghi số bản ghi đã xóa (bản ghi xóa dữ liệu theo RFP). Xóa từng bảng con vì SQLite không tự xóa theo khóa ngoại."""
    if matter.status != MatterStatus.ARCHIVED.value:
        raise ValueError("Chỉ xóa hẳn hồ sơ đã lưu trữ; hãy lưu trữ hồ sơ trước")
    if matter.legal_hold:
        raise ValueError("Hồ sơ đang được giữ theo yêu cầu pháp lý, không được xóa")
    counts = {}
    for name, model in (("annotations", Annotation), ("saved_searches", SavedSearch), ("documents", MatterDocument),
                        ("access", MatterAccess), ("history", ResearchHistory)):
        counts[name] = db.execute(delete(model).where(model.matter_id == matter.id)).rowcount
    _audit(db, actor, "matter.purge", "matter", matter.id, counts)  # không ghi tên hồ sơ / khách hàng đã xóa
    db.delete(matter)
    db.commit()
    return counts


ADMIN_EVENTS = ("auth.", "user.", "access.", "matter.legal_hold", "matter.purge")  # nhật ký quản trị: đăng nhập / xuất, tài khoản, cấp / thu hồi quyền


def list_audit(db: Session, user: CurrentUser, matter: Matter | None, action: str | None, actor: str | None,
               limit: int, offset: int, *, admin_only: bool = False) -> tuple[list[AuditLog], int]:
    """Nhật ký của tổ chức, mới nhất trước. Có matter -> chỉ log của hồ sơ đó và các lượt tra cứu trong hồ sơ.
    admin_only -> chỉ sự kiện quản trị (bảng phân quyền Q16: quản trị không xem nhật ký nghiệp vụ)."""
    stmt = select(AuditLog).where(AuditLog.tenant_id == user.tenant_id)
    if admin_only:
        stmt = stmt.where(or_(*(AuditLog.action.startswith(p) for p in ADMIN_EVENTS)))
    if matter is not None:
        ids = [str(matter.id)] + [str(i) for i in db.scalars(
            select(ResearchHistory.id).where(ResearchHistory.matter_id == matter.id))]
        stmt = stmt.where(AuditLog.resource_id.in_(ids))
    if action:
        stmt = stmt.where(AuditLog.action == action)
    if actor:
        stmt = stmt.where(AuditLog.actor == actor)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(stmt.order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)).all()
    return list(items), total


def verify_audit(db: Session, tenant_id: str) -> dict:
    """Đi lại chuỗi hash của tổ chức: dòng bị sửa (hash không khớp) hoặc bị xóa giữa chuỗi (đứt nối) -> ok=False."""
    rows = db.scalars(select(AuditLog).where(AuditLog.tenant_id == tenant_id, AuditLog.hash.is_not(None))
                      .order_by(AuditLog.created_at, AuditLog.id))
    prev, checked = None, 0
    for row in rows:
        if checked and row.prev_hash != prev:
            return {"ok": False, "checked": checked, "broken_at": str(row.id), "reason": "Mất dòng hoặc sai thứ tự trước dòng này"}
        if audit_digest(row, row.prev_hash) != row.hash:
            return {"ok": False, "checked": checked, "broken_at": str(row.id), "reason": "Nội dung dòng đã bị sửa"}
        prev, checked = row.hash, checked + 1
    return {"ok": True, "checked": checked, "broken_at": None, "reason": None}
