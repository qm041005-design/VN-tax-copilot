"""Lưu tìm kiếm và ghi chú trong hồ sơ (RFP RES 08). Endpoint kiểm quyền hồ sơ trước khi gọi các hàm này."""
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import CurrentUser
from app.models import Annotation, Matter, ResearchHistory, SavedSearch
from app.schemas.workspace import AnnotationCreate, SavedSearchCreate
from app.services.matter_service import _audit
from ai_engine.guardrails import redact_text


def list_searches(db: Session, matter: Matter) -> list[SavedSearch]:
    return list(db.scalars(select(SavedSearch).where(SavedSearch.matter_id == matter.id)
                           .order_by(SavedSearch.created_at.desc())))


def save_search(db: Session, user: CurrentUser, matter: Matter, data: SavedSearchCreate) -> SavedSearch:
    query = data.query.model_dump(mode="json", exclude_none=True)
    query["question"] = redact_text(query["question"]).text  # che CCCD / SĐT / email như khi lưu lịch sử
    row = SavedSearch(matter_id=matter.id, tenant_id=user.tenant_id, created_by=user.user_id, name=data.name, query=query)
    db.add(row)
    db.flush()
    _audit(db, user, "matter.search_saved", "saved_search", row.id, {"matter_id": str(matter.id)})
    db.commit()
    db.refresh(row)
    return row


def delete_search(db: Session, user: CurrentUser, matter: Matter, search_id: uuid.UUID) -> bool:
    row = db.get(SavedSearch, search_id)
    if row is None or row.matter_id != matter.id:
        return False
    db.delete(row)
    _audit(db, user, "matter.search_deleted", "saved_search", search_id, {"matter_id": str(matter.id)})
    db.commit()
    return True


def list_notes(db: Session, item: ResearchHistory) -> list[Annotation]:
    return list(db.scalars(select(Annotation).where(Annotation.history_id == item.id).order_by(Annotation.created_at)))


def add_note(db: Session, user: CurrentUser, item: ResearchHistory, data: AnnotationCreate) -> Annotation:
    row = Annotation(history_id=item.id, matter_id=item.matter_id, tenant_id=user.tenant_id, author=user.user_id,
                     text=redact_text(data.text).text)
    db.add(row)
    db.flush()
    _audit(db, user, "history.note_added", "annotation", row.id, {"history_id": str(item.id)})
    db.commit()
    db.refresh(row)
    return row


def delete_note(db: Session, user: CurrentUser, item: ResearchHistory, note_id: uuid.UUID) -> Annotation | None:
    """Trả ghi chú nếu thuộc lượt này (endpoint còn kiểm người xóa là tác giả); không có -> None."""
    row = db.get(Annotation, note_id)
    if row is None or row.history_id != item.id:
        return None
    if row.author == user.user_id:
        db.delete(row)
        _audit(db, user, "history.note_deleted", "annotation", note_id, {"history_id": str(item.id)})
        db.commit()
    return row
