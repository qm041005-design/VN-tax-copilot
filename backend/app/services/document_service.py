"""Tài liệu khách hàng theo hồ sơ (SCRUM-72, RFP SEC 01 / SEC 03 / Annex A). Endpoint kiểm quyền hồ sơ trước khi gọi.

Tách khỏi kho luật: nằm ở bảng matter_documents, không bao giờ vào legal_chunks nên GET /sources không trả ra được,
và không được dùng làm căn cứ pháp luật. Chữ trong tệp là dữ kiện của khách, là dữ liệu chưa tin cậy.
"""
import hashlib
import subprocess
import sys
import uuid
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session, undefer

from app.core.security import CurrentUser
from app.models import Matter, MatterDocument
from app.services.matter_service import _audit
from ai_engine.guardrails import redact_text
from ai_engine.retrieval.bm25 import BM25Retriever

MAX_BYTES = 10 * 1024 * 1024
MAX_PER_MATTER = 50
MEDIA_TYPES = {"pdf": "application/pdf",
               "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
_MAGIC = {"pdf": b"%PDF-", "docx": b"PK\x03\x04"}
_READER = Path(__file__).with_name("document_text.py")
_PASSAGE, _STEP = 800, 700  # mỗi đoạn 800 ký tự, gối nhau 100 để không cắt mất câu ở ranh giới


class DocumentInvalid(ValueError):
    """Nội dung tệp không dùng được -> 422."""


def clean_name(raw: str | None) -> str:
    """Bỏ đường dẫn và ký tự điều khiển trong tên tệp do client gửi."""
    name = "".join(c for c in (raw or "").replace("\\", "/").rsplit("/", 1)[-1] if c.isprintable())
    return name.strip()[-200:]


def extract_text(content: bytes, kind: str) -> str:
    if not content.startswith(_MAGIC[kind]):
        raise DocumentInvalid(f"Nội dung tệp không phải {kind.upper()}")
    try:
        done = subprocess.run([sys.executable, "-I", str(_READER), kind], input=content, capture_output=True,
                              timeout=60, check=True)
    except subprocess.SubprocessError as exc:
        raise DocumentInvalid("Không đọc được tệp: tệp hỏng, có mật khẩu, có macro hoặc quá dài") from exc
    return done.stdout.decode("utf-8")


def _log(db: Session, user: CurrentUser, action: str, doc: MatterDocument) -> None:
    # Gắn vào hồ sơ để kiểm toán lọc theo hồ sơ là thấy (GET /audit?matter_id=...)
    _audit(db, user, action, "matter", doc.matter_id,
           {"document_id": str(doc.id), "filename": redact_text(doc.filename).text, "sha256": doc.sha256, "size": doc.size})


def save(db: Session, user: CurrentUser, matter: Matter, filename: str, kind: str, content: bytes) -> MatterDocument:
    """Tệp sai -> DocumentInvalid; hồ sơ đủ số tệp -> ValueError."""
    if db.scalar(select(func.count()).select_from(MatterDocument).where(MatterDocument.matter_id == matter.id)) >= MAX_PER_MATTER:
        raise ValueError(f"Hồ sơ đã đủ {MAX_PER_MATTER} tài liệu, hãy xóa bớt")
    text = extract_text(content, kind)
    doc = MatterDocument(matter_id=matter.id, tenant_id=user.tenant_id, uploaded_by=user.user_id, filename=filename,
                         kind=kind, size=len(content), sha256=hashlib.sha256(content).hexdigest(),
                         has_text=bool(text), content=content, text=text)
    db.add(doc)
    db.flush()
    _log(db, user, "document.upload", doc)
    db.commit()
    db.refresh(doc)
    return doc


def _of(matter: Matter):
    return select(MatterDocument).where(MatterDocument.matter_id == matter.id, MatterDocument.tenant_id == matter.tenant_id)


def list_documents(db: Session, matter: Matter) -> list[MatterDocument]:
    return list(db.scalars(_of(matter).order_by(MatterDocument.created_at.desc())))


def get(db: Session, matter: Matter, document_id: uuid.UUID) -> MatterDocument | None:
    return db.scalar(_of(matter).where(MatterDocument.id == document_id))


def read(db: Session, user: CurrentUser, doc: MatterDocument) -> bytes:
    content = doc.content
    _log(db, user, "document.download", doc)
    db.commit()
    return content


def delete(db: Session, user: CurrentUser, doc: MatterDocument) -> None:
    """Xóa hẳn tệp và chữ đã trích; chỉ dòng nhật ký còn lại."""
    _log(db, user, "document.delete", doc)
    db.delete(doc)
    db.commit()


def search(db: Session, user: CurrentUser, matter: Matter, q: str, limit: int) -> list[dict]:
    """Tìm trong tài liệu của ĐÚNG hồ sơ này. Hàm để Thanh / An gọi khi đưa dữ kiện của khách vào tra cứu."""
    # shortcut: lập chỉ mục lại mỗi lần tìm (tối đa 50 tệp); chậm thì cache theo hồ sơ và xóa cache khi thêm / xóa tệp
    docs = {str(d.id): d for d in db.scalars(_of(matter).options(undefer(MatterDocument.text)))}
    passages = [{"passage_id": key, "text": d.text[i:i + _PASSAGE]}
                for key, d in docs.items() for i in range(0, len(d.text), _STEP)]
    hits = BM25Retriever(passages, use_legal_references=False).search(q, limit)
    found = [{"document_id": h["passage_id"], "filename": docs[h["passage_id"]].filename, "text": h["text"]} for h in hits]
    # SEC 04: ghi mã tài liệu đã tìm thấy, không ghi câu tìm vì có thể chứa dữ liệu của khách
    _audit(db, user, "document.search", "matter", matter.id, {"document_ids": sorted({f["document_id"] for f in found})})
    db.commit()
    return found
