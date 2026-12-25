"""
app/models/workspace.py  –  KHÔNG GIAN LÀM VIỆC CỦA HỒ SƠ (RFP RES 08): LƯU TÌM KIẾM, GHI CHÚ
=============================================================================================
Bảng mới nên create_all tự tạo lúc khởi động, không cần migration.
"""
import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base_mixins import utcnow


class SavedSearch(Base):
    """Bộ điều kiện tra cứu đặt tên để chạy lại (câu hỏi, sắc thuế, kỳ, ngày tra cứu, loại văn bản)."""
    __tablename__ = "saved_searches"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    matter_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("matters.id", ondelete="CASCADE"), index=True)
    tenant_id: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[str] = mapped_column(String(64))
    name: Mapped[str] = mapped_column(String(200))
    query: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Annotation(Base):
    """Ghi chú của chuyên viên / người thẩm định trên một lượt tra cứu. Không đổi nội dung bản đã gửi hay đã duyệt."""
    __tablename__ = "annotations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    history_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("research_history.id", ondelete="CASCADE"), index=True)
    matter_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("matters.id", ondelete="CASCADE"))
    tenant_id: Mapped[str] = mapped_column(String(64))
    author: Mapped[str] = mapped_column(String(64))
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
