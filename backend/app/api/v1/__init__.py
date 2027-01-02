"""
app/api/v1/__init__.py  –  GOM TẤT CẢ ROUTER CỦA PHIÊN BẢN API v1
=================================================================
Mọi endpoint v1 nằm dưới tiền tố /api/v1. Có router mới (vd /research, /export)
thì: tạo file trong thư mục này, rồi thêm 1 dòng `api_router.include_router(...)` bên dưới.
Dùng "v1" để sau này đổi cấu trúc lớn có thể ra v2 mà không phá client cũ (ARC 02 – versioned APIs).
"""
from fastapi import APIRouter, Depends

from app.api.v1 import admin, auth, documents, matters, research, reviews, sources, workspace
from app.core.security import CurrentUser, get_current_user

api_router = APIRouter(prefix="/api/v1")


@api_router.get("/me", tags=["System"], summary="Người đang đăng nhập và vai trò")
def me(user: CurrentUser = Depends(get_current_user)):
    """Frontend dùng để hiện tên, vai trò và chỉ bật nút Phê duyệt khi can_review = true."""
    return user.as_dict()
api_router.include_router(auth.router)
api_router.include_router(matters.router)
api_router.include_router(sources.router)
api_router.include_router(research.router)
api_router.include_router(admin.router)
api_router.include_router(reviews.router)
api_router.include_router(workspace.router)
api_router.include_router(documents.router)
