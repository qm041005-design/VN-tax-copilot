"""
app/api/v1/auth.py  –  ĐĂNG NHẬP TÀI KHOẢN DEMO (SCRUM-55)
==========================================================
POST /api/v1/auth/login  {"username", "password"}  ->  token có hạn + thông tin người dùng (giống GET /me).
Frontend lưu token, gửi kèm mọi request:  Authorization: Bearer <access_token>.
POST /api/v1/auth/logout  ->  204; mọi token đăng nhập của người đó hết hiệu lực ngay (cả máy khác).
Gặp 401 (hết hạn, đổi mật khẩu, bị khóa, đã đăng xuất) -> quay lại màn hình đăng nhập.
Không có đăng ký: tài khoản do quản trị tạo ở /api/v1/admin/users (RFP SEC 01, sau này thêm SSO + MFA).
"""
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, authenticate, current_from, get_current_user, issue_token, login_enabled
from app.models import User
from app.services import matter_service as svc

router = APIRouter(prefix="/auth", tags=["Auth (Đăng nhập)"])
logger = logging.getLogger(__name__)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64, examples=["chuyenvien"])
    password: str = Field(min_length=1, max_length=256)


@router.post("/login", summary="Đăng nhập, nhận token có hạn")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    """Sai tên hoặc mật khẩu -> 401 cùng một thông báo (không lộ tên đăng nhập nào có thật).
    shortcut: chưa khóa tài khoản khi thử sai nhiều lần (mỗi lần thử đã chậm ~0,2 giây); lên Internet thì thêm giới hạn ở proxy."""
    if not login_enabled():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Máy chủ chưa cấu hình AUTH_SECRET, chưa đăng nhập được")
    username = data.username.strip()
    account = authenticate(db, username, data.password)
    if account is None:
        logger.warning("Đăng nhập thất bại: %r", username)  # %r: không để ký tự xuống dòng giả dòng log
        svc.log_login_failed(db, username)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sai tên đăng nhập hoặc mật khẩu")
    token, expires = issue_token(account)
    user = current_from(account)
    svc.log_login(db, user)
    return {"access_token": token, "token_type": "bearer",
            "expires_at": datetime.fromtimestamp(expires, timezone.utc).isoformat(), "user": user.as_dict()}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Đăng xuất, vô hiệu mọi token của tài khoản")
def logout(db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    """Tăng token_version: token đang dùng (kể cả ở máy khác) trả 401 từ request sau, kể cả token SSO.
    Frontend đăng nhập SSO thì gọi thêm logout của Keycloak để đóng phiên bên đó. Token cố định AUTH_TOKENS không bị ảnh hưởng."""
    account = db.get(User, user.user_id)
    if account is not None and account.tenant_id == user.tenant_id:
        account.token_version = (account.token_version or 0) + 1
        account.logged_out_at = datetime.now(timezone.utc)  # token SSO cấp trước lúc này cũng hết hiệu lực
        svc.log_logout(db, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
