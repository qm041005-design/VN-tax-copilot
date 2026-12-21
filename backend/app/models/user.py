"""
app/models/user.py  –  TÀI KHOẢN NGƯỜI DÙNG & QUYỀN TRUY CẬP HỒ SƠ (SCRUM-55, RFP SEC 01)
========================================================================================
users          : tài khoản do quản trị tạo trên trang quản trị (không có đăng ký).
                 roles = chuỗi vai trò cách nhau dấu phẩy, vd "admin,reviewer" (admin muốn duyệt thì cấp thêm reviewer).
                 is_active = False -> khóa: không đăng nhập được, token đang dùng mất hiệu lực ngay.
matter_access  : ai được xem hồ sơ nào ngoài người tạo (quản trị cấp quyền / phân công thẩm định).
Bảng mới nên create_all tự tạo lúc khởi động; cột token_version thêm sau -> migration 010.
"""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Uuid, false
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base_mixins import utcnow


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)   # tên đăng nhập, cũng là actor trong log
    tenant_id: Mapped[str] = mapped_column(String(64), index=True)
    display_name: Mapped[str] = mapped_column(String(128), default="")
    roles: Mapped[str] = mapped_column(String(64))
    password_hash: Mapped[str] = mapped_column(String(256))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    token_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")  # tăng khi đăng xuất -> token cũ hết hiệu lực
    # Token SSO (Keycloak) cấp trước thời điểm này bị từ chối: đăng xuất là phiên cũ không dùng lại được (KT01)
    logged_out_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class MatterAccess(Base):
    __tablename__ = "matter_access"

    matter_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("matters.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    tenant_id: Mapped[str] = mapped_column(String(64))
    granted_by: Mapped[str] = mapped_column(String(64))
    # Q11, Q11b, Q15: quyền đọc (có dòng này), xuất báo cáo và xuất JSON cấp tách riêng theo từng hồ sơ
    can_export: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    can_export_json: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
