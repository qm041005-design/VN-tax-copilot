"""
app/main.py  –  ĐIỂM KHỞI ĐỘNG CỦA ỨNG DỤNG (entry point)
=========================================================
Chạy bằng:  uvicorn app.main:app --reload
(`app.main:app` = biến `app` trong file app/main.py)

File này làm 3 việc:
    1. Tạo đối tượng FastAPI (kèm tiêu đề/mô tả cho trang Swagger /docs).
    2. Khi server khởi động: tạo các bảng trong DB nếu chưa có.
    3. Bật CORS, gắn router API v1 và endpoint /health.
"""
import logging
import re
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exception_handlers import http_exception_handler
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.v1 import api_router
from app.core.config import settings
from app.core.request_context import current_request_id
from app.core.database import Base, SessionLocal, engine
from app.core.security import seed_users
from app.services.matter_service import log_denied
import app.models  # noqa: F401  (bắt buộc import để Base biết có những bảng nào)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Code chạy 1 lần khi server bật (phần trước `yield`) và khi tắt (phần sau yield)."""
    # Sprint 1-2: tự tạo bảng cho nhanh. create_all KHÔNG sửa bảng đã tồn tại,
    # nên khi đổi cấu trúc cột phải chuyển sang Alembic migration (việc của sprint sau).
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_users(db)  # tài khoản khai trong AUTH_USERS -> bảng users (chỉ lần đầu)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API backend cho Trợ lý AI tra cứu Thuế Việt Nam (VN-tax-copilot). "
                "Tài liệu Swagger tự động tại `/docs`, ReDoc tại `/redoc`.",
    lifespan=lifespan,
)

# CORS: cho phép frontend (khác cổng, vd http://localhost:3000) gọi trực tiếp backend từ trình duyệt.
# Trình duyệt gửi request "preflight" (OPTIONS) trước các request POST/PATCH/DELETE hoặc có header
# tùy chỉnh (X-User-Id...); không có middleware này thì preflight trả 405 và request thật bị chặn.
# Origin được phép cấu hình bằng biến môi trường CORS_ORIGINS (không dùng "*").
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,  # không dùng cookie
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    # Authorization: Bearer <token> (xem core/security.py). Thiếu ở đây thì trình duyệt chặn preflight.
    allow_headers=["Content-Type", "Authorization", "X-Request-ID"],
    # Mặc định JS cross-origin KHÔNG đọc được các header này: X-Total-Count để phân trang lịch sử,
    # Content-Disposition để lấy tên file khi tải báo cáo Word.
    expose_headers=["X-Total-Count", "Content-Disposition", "X-Request-ID"],
    max_age=600,  # trình duyệt nhớ kết quả preflight 10 phút, đỡ gọi OPTIONS lặp lại
)

log = logging.getLogger(__name__)
_SAFE_ID = re.compile(r"[A-Za-z0-9._-]{8,64}")


@app.middleware("http")
async def request_id(request: Request, call_next):
    """RFP ARC 04: mỗi request có mã an toàn để lần theo log/audit. Mã client gửi sai dạng -> tự sinh mã mới."""
    rid = request.headers.get("X-Request-ID", "")
    rid = rid if _SAFE_ID.fullmatch(rid) else uuid.uuid4().hex
    token = current_request_id.set(rid)
    try:
        response = await call_next(request)
    finally:
        current_request_id.reset(token)
    response.headers["X-Request-ID"] = rid
    return response


@app.exception_handler(StarletteHTTPException)
async def log_forbidden(request: Request, exc: StarletteHTTPException):
    """403 của người đã đăng nhập -> nhật ký access.denied (ai, gọi gì, lý do). Ghi lỗi thì vẫn trả 403 như thường."""
    user = getattr(request.state, "user", None)
    if exc.status_code == 403 and user is not None:
        try:
            await run_in_threadpool(log_denied, user, request.method, request.url.path, str(exc.detail))
        except Exception:  # noqa: BLE001  nhật ký phụ không được làm hỏng phản hồi chính
            log.exception("Không ghi được access.denied")
    return await http_exception_handler(request, exc)


app.include_router(api_router)  # gắn toàn bộ /api/v1/...


@app.get("/health", tags=["System"], summary="Kiểm tra trạng thái service + kết nối DB")
def health():
    """
    Dùng cho: kiểm tra nhanh server sống chưa, DevOps (nhóm 3) dùng cho healthcheck Docker/CI.
    status = "ok" khi chạy được `SELECT 1` trên DB, ngược lại "degraded".
    """
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    # ai_enabled: server có cấu hình model không (không gọi thử model) -> frontend báo "AI chưa bật" thay vì chờ lỗi.
    ai_enabled = bool(settings.research_assessor and settings.research_completion)
    return {"status": "ok" if db_ok else "degraded", "database": db_ok, "ai_enabled": ai_enabled,
            "version": settings.app_version}
