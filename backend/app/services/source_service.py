"""
app/services/source_service.py  –  TÌM KIẾM & XEM NGUỒN LUẬT (đọc bảng legal_documents / legal_chunks)
=====================================================================================================
Văn bản pháp luật là dữ liệu CÔNG KHAI, dùng chung mọi tenant -> không lọc theo tenant_id
(nhưng endpoint vẫn bắt đăng nhập).
"""
from collections import OrderedDict
from datetime import date, datetime, time
from hashlib import blake2b
from threading import RLock

from sqlalchemy import select
from sqlalchemy.orm import Session, contains_eager

from app.models import LegalChunk, LegalDocument, LegalDocumentTaxScope
from app.models.legal_source import STATUS_UNKNOWN
from app.schemas.source import SourceDetail, SourceHit
from app.services.legal_metadata import clause_label, period_bounds
from ai_engine.retrieval.bm25 import BM25Retriever, recommend_limit, tokenize

SNIPPET_LEN = 300
RETRIEVER_CACHE_SIZE = 8
_RETRIEVER_CACHE: OrderedDict[bytes, BM25Retriever] = OrderedDict()
_RETRIEVER_CACHE_LOCK = RLock()
_FINGERPRINT_FIELDS = (
    "passage_id", "text", "article_title", "legal_identifier", "article_number",
    "clause_number", "point_letter", "hierarchy_level", "doc_type",
)


def _retriever_key(passages: list[dict]) -> bytes:
    """Fingerprint every field used by ranking so edits naturally invalidate the cache."""
    digest = blake2b(digest_size=20)
    for passage in passages:
        for field in _FINGERPRINT_FIELDS:
            value = str(passage.get(field) or "").encode("utf-8")
            digest.update(len(value).to_bytes(4, "big"))
            digest.update(value)
    return digest.digest()


def _get_retriever(passages: list[dict]) -> BM25Retriever:
    key = _retriever_key(passages)
    with _RETRIEVER_CACHE_LOCK:
        cached = _RETRIEVER_CACHE.get(key)
        if cached is not None:
            _RETRIEVER_CACHE.move_to_end(key)
            return cached

    retriever = BM25Retriever(passages)
    with _RETRIEVER_CACHE_LOCK:
        cached = _RETRIEVER_CACHE.get(key)
        if cached is not None:
            _RETRIEVER_CACHE.move_to_end(key)
            return cached
        _RETRIEVER_CACHE[key] = retriever
        while len(_RETRIEVER_CACHE) > RETRIEVER_CACHE_SIZE:
            _RETRIEVER_CACHE.popitem(last=False)
    return retriever


def search(db: Session, q: str, doc_type: str | None = None, as_of: date | None = None,
           limit: int | None = None, *, tax_type: str | None = None,
           tax_period: str | None = None) -> list[tuple[LegalChunk, float]]:
    """Filter candidates before BM25; date overlap is NOT legal applicability.

    A tax period takes precedence over the research date. Unknown legal dates
    remain candidates for expert checking, never verified authorities.
    """
    if not tokenize(q):
        return []
    if limit is None:
        limit = recommend_limit(q)
    if limit <= 0:
        return []
    stmt = select(LegalChunk).join(LegalChunk.document).options(contains_eager(LegalChunk.document))
    if doc_type:
        stmt = stmt.where(LegalDocument.doc_type == doc_type.upper())
    if tax_type:
        stmt = stmt.where(LegalDocument.id.in_(select(LegalDocumentTaxScope.doc_id).where(
            LegalDocumentTaxScope.tax_type == tax_type)))
    bounds = period_bounds(tax_period)
    if bounds or as_of:
        start, end = bounds or (as_of, as_of)
        stmt = stmt.where(
            (LegalDocument.effective_date.is_(None)) |
            (LegalDocument.effective_date <= datetime.combine(end, time.max)),
            (LegalDocument.expiry_date.is_(None)) |
            (LegalDocument.expiry_date > datetime.combine(start, time.min)),
            # Một Khoản/Điểm sửa đổi có thể có ngày hiệu lực riêng, muộn hơn văn bản chứa nó
            (LegalChunk.effective_date.is_(None)) |
            (LegalChunk.effective_date <= datetime.combine(end, time.max)))
    chunks = list(db.scalars(stmt.order_by(LegalChunk.id)).all())
    lookup = {str(c.id): c for c in chunks}
    passages = [
        {"passage_id": str(c.id), "text": c.content, "article_title": c.article_title,
         "legal_identifier": c.document.doc_code, "article_number": c.article_number,
         "clause_number": clause_label(c.clause_number), "point_letter": c.point_letter,
         "hierarchy_level": c.hierarchy_level or c.document.hierarchy_level,
         "doc_type": c.document.doc_type}
        for c in chunks
    ]
    hits = _get_retriever(passages).search(q, limit)
    return [(lookup[h["passage_id"]], h["score"]) for h in hits]


def get_chunk(db: Session, chunk_id: int) -> LegalChunk | None:
    return db.scalar(select(LegalChunk).join(LegalChunk.document)
                     .options(contains_eager(LegalChunk.document)).where(LegalChunk.id == chunk_id))


def to_hit(chunk: LegalChunk) -> SourceHit:
    doc = chunk.document
    return SourceHit(
        source_id=str(chunk.id), title=doc.title, legal_identifier=doc.doc_code,
        dieu=chunk.article_number, khoan=clause_label(chunk.clause_number),
        diem=(chunk.point_letter or "").strip() or None,
        url=chunk.source_url or doc.source_url, citation_path=chunk.citation_path,
        source_page=chunk.source_page, version=doc.version,
        doc_type=doc.doc_type, hierarchy_level=chunk.hierarchy_level,
        # Trạng thái riêng của đoạn (vd 1 Khoản bị sửa đổi) ưu tiên hơn trạng thái cả văn bản
        status=chunk.status if chunk.status and chunk.status != STATUS_UNKNOWN else doc.status or STATUS_UNKNOWN,
        effective_date=chunk.effective_date or doc.effective_date, expiry_date=doc.expiry_date,
        snippet=chunk.content[:SNIPPET_LEN],
    )


def to_detail(chunk: LegalChunk) -> SourceDetail:
    doc = chunk.document
    return SourceDetail(**to_hit(chunk).model_dump(), content=chunk.content, article_title=chunk.article_title,
                        issuer=doc.issuer)
