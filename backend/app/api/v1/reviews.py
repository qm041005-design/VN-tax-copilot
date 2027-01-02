"""
app/api/v1/reviews.py  –  HÀNG CHỜ THẨM ĐỊNH
=============================================
GET /api/v1/reviews/pending: người thẩm định xem các bản đang chờ mình duyệt trong những hồ sơ được giao,
tổng số ở header X-Total-Count (để hiện số trên menu). Chỉ có thông tin tóm tắt, đọc nội dung thì mở lịch sử hồ sơ.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.schemas.matter import ReviewQueueItem
from app.services import matter_service as svc

router = APIRouter(prefix="/reviews", tags=["Reviews (Thẩm định)"])


@router.get("/pending", response_model=list[ReviewQueueItem], summary="Các bản đang chờ tôi thẩm định")
def pending_reviews(response: Response, limit: int = Query(default=20, ge=1, le=100), offset: int = Query(default=0, ge=0),
                    db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    """Không có vai trò thẩm định -> 403. Bỏ các bản do chính mình soạn hoặc gửi; cũ nhất lên đầu."""
    if not user.can_review:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ chuyên gia thẩm định (reviewer) có hàng chờ thẩm định")
    items, total = svc.list_review_queue(db, user, limit, offset)
    response.headers["X-Total-Count"] = str(total)
    return items
