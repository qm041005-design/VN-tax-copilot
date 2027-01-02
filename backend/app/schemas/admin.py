"""app/schemas/admin.py  –  DỮ LIỆU VÀO/RA CỦA TRANG QUẢN TRỊ (tài khoản, quyền hồ sơ, nhật ký)."""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.security import parse_roles


class _Roles(BaseModel):
    @field_validator("roles", check_fields=False)
    @classmethod
    def _roles(cls, v):
        return None if v is None else list(parse_roles(v))


class UserCreate(_Roles):
    user_id: str = Field(pattern=r"^[a-z0-9._-]{3,64}$", examples=["nguyenvana"], description="Tên đăng nhập")
    display_name: str = Field("", max_length=128, examples=["Nguyễn Văn A"])
    roles: list[str] = Field(examples=[["researcher"]])
    password: str = Field(min_length=8, max_length=256, description="Mật khẩu tạm, đưa riêng cho nhân viên")


class UserUpdate(_Roles):
    display_name: str | None = Field(None, max_length=128)
    roles: list[str] | None = None
    is_active: bool | None = Field(None, description="false = khóa, true = mở khóa")
    password: str | None = Field(None, min_length=8, max_length=256, description="Đặt lại mật khẩu")


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: str
    tenant_id: str
    display_name: str
    roles: list[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @field_validator("roles", mode="before")
    @classmethod
    def _split(cls, v):
        return v.split(",") if isinstance(v, str) else v


class LegalHold(BaseModel):
    hold: bool


class AccessGrant(BaseModel):
    """Bỏ trống trường nào thì giữ nguyên giá trị cũ (cấp mới thì là false)."""
    can_export: bool | None = None
    can_export_json: bool | None = None


class AccessOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    matter_id: uuid.UUID
    user_id: str
    granted_by: str
    can_export: bool
    can_export_json: bool
    created_at: datetime


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    actor: str
    action: str
    resource_type: str
    resource_id: str
    detail: dict
    created_at: datetime
    hash: str | None = None
