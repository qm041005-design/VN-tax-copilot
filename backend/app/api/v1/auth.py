"""
app/api/v1/auth.py  –  ĐĂNG NHẬP TÀI KHOẢN DEMO (SCRUM-55)
==========================================================
POST /api/v1/auth/login  {"username", "password"}  ->  token có hạn + thông tin người dùng (giống GET /me).
Frontend lưu token, gửi kèm mọi request:  Authorization: Bearer <access_token>.
Gặp 401 (hết hạn, đổi mật khẩu, bị khóa tài khoản) -> quay lại màn hình đăng nhập. Đăng xuất = xóa token ở trình duyệt.
Không có đăng ký: tài khoản do quản trị tạo ở /api/v1/admin/users (RFP SEC 01, sau này thêm SSO + MFA).
"""
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import authenticate, current_from, issue_token, login_enabled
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
