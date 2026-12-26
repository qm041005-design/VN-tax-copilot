"""
app/core/security.py  –  XÁC THỰC TỐI THIỂU CHO MÔI TRƯỜNG THỬ NGHIỆM
====================================================================
Client gửi header:   Authorization: Bearer <token>
Token được cấp sẵn trong biến môi trường AUTH_TOKENS (xem core/config.py), mỗi token gắn với
1 user_id + 1 tenant_id. Thiếu / sai token -> 401. tenant_id KHÔNG còn do client tự khai.

Hai loại token đều dùng được:
    1. Token cố định trong AUTH_TOKENS (cho test, CI, gọi máy với máy).
    2. Token đăng nhập (SCRUM-55): POST /api/v1/auth/login với tài khoản trong bảng users -> token ký HMAC,
       hết hạn sau AUTH_TOKEN_MINUTES. Đổi mật khẩu, khóa tài khoản hay đổi vai trò -> có hiệu lực ngay ở request sau
       (mỗi request đọc lại tài khoản từ DB). Tài khoản tạo trên trang quản trị; AUTH_USERS chỉ để tạo sẵn lần đầu.

Trên Swagger (/docs): bấm nút "Authorize", dán token (không cần gõ chữ "Bearer").

Vai trò (RFP SEC 01), một người có thể nhiều vai trò: researcher tra cứu, reviewer phê duyệt, admin quản trị tài khoản
và cấp quyền hồ sơ (muốn duyệt thì cấp thêm reviewer), auditor chỉ xem.
    3. Token SSO + MFA của Keycloak (SCRUM-61) khi có OIDC_ISSUER: xem app/core/oidc.py.
"""
import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from sqlalchemy.orm import Session

from app.core.config import ROLES, settings
from app.core.database import get_db
from app.core.oidc import user_from_sso_token
from app.models.user import User

_bearer = HTTPBearer(auto_error=False, description="Token đăng nhập (POST /api/v1/auth/login) hoặc token trong AUTH_TOKENS")
_TOKENS = settings.auth_token_map  # đọc 1 lần lúc khởi động; sai định dạng thì app không chạy
PBKDF2_ROUNDS = 260_000  # mỗi lần thử mật khẩu tốn ~0,2 giây -> đoán mò rất chậm


@dataclass
class CurrentUser:
    """Thông tin người gọi, truyền vào các hàm service."""
    user_id: str
    tenant_id: str
    roles: tuple[str, ...] = ("researcher",)

    @property
    def role(self) -> str:
        return self.roles[0]  # vai trò chính, để hiển thị

    @property
    def can_write(self) -> bool:
        return "researcher" in self.roles  # bảng phân quyền Q02/Q04/Q06: chỉ chuyên viên tạo hồ sơ, hỏi, sửa, gửi duyệt

    @property
    def can_review(self) -> bool:
        return "reviewer" in self.roles

    @property
    def is_admin(self) -> bool:
        return "admin" in self.roles

    def as_dict(self) -> dict:
        """Thông tin trả cho frontend (GET /me, đăng nhập): hiện tên, vai trò, bật/tắt nút theo quyền."""
        return {"user_id": self.user_id, "tenant_id": self.tenant_id, "role": self.role, "roles": list(self.roles),
                "can_write": self.can_write, "can_review": self.can_review, "is_admin": self.is_admin}


def parse_roles(value: str | list[str]) -> tuple[str, ...]:
    """"admin,reviewer" hoặc ["admin","reviewer"] -> ("reviewer","admin") theo thứ tự ROLES; rỗng/lạ -> ValueError."""
    items = {r.strip() for r in (value.split(",") if isinstance(value, str) else value) if r.strip()}
    if not items or not items <= set(ROLES):
        raise ValueError("Vai trò phải là một hoặc nhiều trong: " + ", ".join(ROLES))
    return tuple(r for r in ROLES if r in items)


def current_from(user: User) -> CurrentUser:
    return CurrentUser(user.user_id, user.tenant_id, parse_roles(user.roles))


def hash_password(password: str) -> str:
    """Băm mật khẩu (lưu trong users.password_hash): pbkdf2_sha256.<số vòng>.<salt hex>.<hash hex>."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ROUNDS)
    return f"pbkdf2_sha256.{PBKDF2_ROUNDS}.{salt.hex()}.{digest.hex()}"


def _password_ok(password: str, hashed: str) -> bool:
    _, rounds, salt, digest = hashed.split(".")
    got = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(rounds))
    return hmac.compare_digest(got.hex(), digest)


_DUMMY_HASH = hash_password(secrets.token_hex(8))  # tên đăng nhập sai vẫn tốn thời gian như sai mật khẩu


def authenticate(db: Session, username: str, password: str) -> User | None:
    """Đúng tên + mật khẩu + tài khoản chưa khóa -> User; sai -> None (không cho biết sai chỗ nào)."""
    user = db.get(User, username)
    ok = _password_ok(password, user.password_hash if user else _DUMMY_HASH)
    return user if user and ok and user.is_active else None


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def login_enabled() -> bool:
    """Token đăng nhập chỉ an toàn khi có khóa ký đủ dài (tài khoản có thể tồn tại trong DB dù AUTH_USERS đã xóa)."""
    return len(settings.auth_secret) >= 32


def _signature(payload: str, user: User) -> str:
    # Khóa ký gồm mật khẩu đã băm + token_version: đổi mật khẩu hoặc đăng xuất thì mọi token cũ của người đó hết hiệu lực
    key = f"{settings.auth_secret}{user.password_hash}.{user.token_version or 0}".encode()
    return _b64(hmac.new(key, payload.encode(), hashlib.sha256).digest())


def issue_token(user: User) -> tuple[str, int]:
    """Token đăng nhập = <nội dung base64>.<chữ ký HMAC-SHA256>; trả (token, hạn dùng dạng Unix time)."""
    expires = int(time.time()) + settings.auth_token_minutes * 60
    payload = _b64(json.dumps({"sub": user.user_id, "exp": expires}, separators=(",", ":")).encode())
    return f"{payload}.{_signature(payload, user)}", expires


def _user_from_login_token(db: Session, token: str) -> CurrentUser | None:
    """Kiểm chữ ký, hạn dùng, tài khoản còn và chưa bị khóa; sai bất kỳ điều gì -> None."""
    payload, _, sig = token.partition(".")
    if len(token) > 1024 or not login_enabled():  # token thật chỉ ~150 ký tự; chặn sớm chuỗi lạ
        return None
    try:
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (ValueError, RecursionError):
        return None
    sub = data.get("sub") if isinstance(data, dict) else None
    user = db.get(User, sub) if isinstance(sub, str) and len(sub) <= 64 else None
    if (user is None or not user.is_active
            or not hmac.compare_digest(sig.encode(), _signature(payload, user).encode())
            or type(data.get("exp")) is not int or data["exp"] < time.time()):
        return None
    return current_from(user)


def get_current_user(request: Request, cred: HTTPAuthorizationCredentials | None = Depends(_bearer),
                     db: Session = Depends(get_db)) -> CurrentUser:
    """Dependency FastAPI: kiểm tra Bearer token, trả về CurrentUser; sai/thiếu/hết hạn -> 401.
    Ghi người gọi vào request.state.user để main.py ghi nhật ký khi bị từ chối quyền (403)."""
    user = _resolve_user(cred, db)
    request.state.user = user
    return user


def _resolve_user(cred: HTTPAuthorizationCredentials | None, db: Session) -> CurrentUser:
    if cred is not None:
        # compare_digest: so sánh thời gian hằng, tránh đoán token qua thời gian phản hồi
        for token, (user_id, tenant_id, role) in _TOKENS.items():
            if secrets.compare_digest(token.encode(), cred.credentials.encode()):
                return CurrentUser(user_id=user_id, tenant_id=tenant_id, roles=parse_roles(role.replace("+", ",")))
        user = _user_from_login_token(db, cred.credentials)
        if user is not None:
            return user
        sso = user_from_sso_token(db, cred.credentials)
        if sso is not None:
            return current_from(sso)
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Chưa đăng nhập hoặc token không hợp lệ",
                        headers={"WWW-Authenticate": "Bearer"})


def require_writer(user: CurrentUser) -> None:
    """Chỉ chuyên viên (researcher) tạo / sửa hồ sơ, tra cứu, sửa bản nháp, gửi thẩm định; vai trò khác -> 403."""
    if not user.can_write:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ chuyên viên thuế được tạo, sửa hoặc gửi nội dung hồ sơ")


def require_admin(user: CurrentUser) -> None:
    if not user.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ quản trị viên được làm thao tác này")


def seed_users(db: Session) -> None:
    """Tạo sẵn tài khoản khai trong AUTH_USERS nếu DB chưa có (quản trị đầu tiên). Không ghi đè tài khoản đã có."""
    for user_id, (tenant_id, role, hashed) in settings.auth_user_map.items():
        if db.get(User, user_id) is None:
            db.add(User(user_id=user_id, tenant_id=tenant_id, roles=",".join(parse_roles(role.replace("+", ","))),
                        password_hash=hashed))
    db.commit()
