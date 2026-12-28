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

from sqlalchemy import func, inspect, select
from sqlalchemy.orm import Session, contains_eager
from sqlalchemy.orm.attributes import set_committed_value

from app.core.config import settings
from app.models import LegalApplicability, LegalChunk, LegalDocument, LegalDocumentTaxScope
from app.models.legal_source import STATUS_UNKNOWN
from app.schemas.source import SourceDetail, SourceHit
from app.services.legal_metadata import clause_label, date_status, period_bounds, tax_year_exception
from ai_engine.retrieval.bm25 import BM25Retriever, recommend_limit, tokenize

SNIPPET_LEN = 300
RETRIEVER_CACHE_SIZE = 8
VALID_RETRIEVAL_MODES = ("bm25", "semantic", "hybrid", "hybrid_rerank")
_RETRIEVER_CACHE: OrderedDict[bytes, BM25Retriever] = OrderedDict()
_SEMANTIC_CACHE: OrderedDict[tuple[bytes, str], object] = OrderedDict()
_MODEL_SINGLETONS: dict[tuple[str, str, str], object] = {}
_RETRIEVER_CACHE_LOCK = RLock()
_FINGERPRINT_FIELDS = (
    "passage_id", "text", "article_title", "legal_identifier", "article_number",
    "clause_number", "point_letter", "hierarchy_level", "doc_type", "citation_path",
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


def load_search_candidates(db: Session, doc_type: str | None = None, as_of: date | None = None,
                           *, tax_type: str | None = None,
                           tax_period: str | None = None, text: str = "") -> list[LegalChunk]:
    """Filter candidates before BM25; date overlap is NOT legal applicability.

    A tax period takes precedence over the research date. Unknown legal dates
    remain candidates for expert checking, never verified authorities.
    `text` (câu hỏi + tình tiết) quyết định ngoại lệ "áp dụng từ kỳ tính thuế năm X" có dùng được không.
    """
    stmt = select(LegalChunk).join(LegalChunk.document).options(contains_eager(LegalChunk.document))
    rules: dict[int, list[LegalApplicability]] = {}
    # DB mẫu đo truy hồi (evaluation/datasets/legal_pilot) tạo trước khi có bảng này: coi như không có ngoại lệ
    if inspect(db.connection()).has_table(LegalApplicability.__tablename__):
        for rule in db.scalars(select(LegalApplicability)):
            rules.setdefault(rule.doc_id, []).append(rule)
    if doc_type:
        stmt = stmt.where(LegalDocument.doc_type == doc_type.upper())
    if tax_type:
        stmt = stmt.where(LegalDocument.id.in_(select(LegalDocumentTaxScope.doc_id).where(
            LegalDocumentTaxScope.tax_type == tax_type)))
    bounds = period_bounds(tax_period)
    if bounds or as_of:
        start, end = bounds or (as_of, as_of)
        effective_date = func.coalesce(LegalChunk.effective_date, LegalDocument.effective_date)
        early = [doc_id for doc_id, r in rules.items() if tax_year_exception(r, text, tax_period)]
        stmt = stmt.where(
            effective_date.is_(None) | (effective_date <= datetime.combine(end, time.max)) |
            (LegalDocument.id.in_(early) & (effective_date == LegalDocument.effective_date)),
            (LegalDocument.expiry_date.is_(None)) |
            (LegalDocument.expiry_date > datetime.combine(start, time.min)),
            (LegalChunk.expiry_date.is_(None)) |
            (LegalChunk.expiry_date > datetime.combine(start, time.min)),
        )
    chunks = list(db.scalars(stmt.order_by(LegalChunk.id)).all())
    for doc in {c.document for c in chunks}:
        set_committed_value(doc, "applicability", rules.get(doc.id, []))  # đã đọc ở trên, khỏi truy vấn lại từng văn bản
    return chunks


def _get_encoder():
    model = settings.retrieval_embedding_model
    cache_dir = settings.retrieval_model_cache_dir
    sig = ("encoder", model, cache_dir)
    with _RETRIEVER_CACHE_LOCK:
        cached = _MODEL_SINGLETONS.get(sig)
        if cached is not None:
            return cached
    from ai_engine.retrieval.semantic import FastEmbedEncoder

    encoder = FastEmbedEncoder(model_name=model, cache_dir=cache_dir or None)
    with _RETRIEVER_CACHE_LOCK:
        _MODEL_SINGLETONS[sig] = encoder
    return encoder


def _get_reranker():
    model = settings.retrieval_reranker_model
    cache_dir = settings.retrieval_model_cache_dir
    sig = ("reranker", model, cache_dir)
    with _RETRIEVER_CACHE_LOCK:
        cached = _MODEL_SINGLETONS.get(sig)
        if cached is not None:
            return cached
    from ai_engine.reranker.cross_encoder import FastEmbedCrossEncoderReranker, FeatureReranker

    if model.lower() in ("feature", "legal-feature-reranker-v1"):
        reranker = FeatureReranker()
    else:
        reranker = FastEmbedCrossEncoderReranker(model_name=model, cache_dir=cache_dir or None)
    with _RETRIEVER_CACHE_LOCK:
        _MODEL_SINGLETONS[sig] = reranker
    return reranker


def _get_semantic_retriever(db: Session, passages: list[dict], chunks: list[LegalChunk], encoder):
    from ai_engine.retrieval.pgvector_store import load_pgvector_embeddings
    from ai_engine.retrieval.semantic import DiskVectorCache, SemanticRetriever

    key = (_retriever_key(passages), encoder.model_name)
    with _RETRIEVER_CACHE_LOCK:
        cached = _SEMANTIC_CACHE.get(key)
        if cached is not None:
            _SEMANTIC_CACHE.move_to_end(key)
            return cached

    precomputed = load_pgvector_embeddings(db, encoder.model_name, [c.id for c in chunks])
    disk_cache = (
        DiskVectorCache(settings.retrieval_vector_cache_path)
        if settings.retrieval_vector_cache_path
        else None
    )
    retriever = SemanticRetriever(
        passages,
        encoder,
        vector_cache=disk_cache,
        precomputed_embeddings=precomputed,
    )
    with _RETRIEVER_CACHE_LOCK:
        cached = _SEMANTIC_CACHE.get(key)
        if cached is not None:
            _SEMANTIC_CACHE.move_to_end(key)
            return cached
        _SEMANTIC_CACHE[key] = retriever
        while len(_SEMANTIC_CACHE) > RETRIEVER_CACHE_SIZE:
            _SEMANTIC_CACHE.popitem(last=False)
    return retriever


def _chunks_to_passages(chunks: list[LegalChunk]) -> list[dict]:
    return [
        {"passage_id": str(c.id), "text": c.content, "article_title": c.article_title,
         "legal_identifier": c.document.doc_code, "article_number": c.article_number,
         "clause_number": clause_label(c.clause_number), "point_letter": c.point_letter,
         "citation_path": c.citation_path,
         "hierarchy_level": c.hierarchy_level or c.document.hierarchy_level,
         "doc_type": c.document.doc_type}
        for c in chunks
    ]


def build_retriever(chunks: list[LegalChunk], *, use_legal_references: bool = True) -> BM25Retriever:
    return BM25Retriever(_chunks_to_passages(chunks), use_legal_references=use_legal_references)


def search(db: Session, q: str, doc_type: str | None = None, as_of: date | None = None,
           limit: int | None = 10, *, tax_type: str | None = None,
           tax_period: str | None = None, facts: str | None = None,
           mode: str | None = None, encoder=None, reranker=None) -> list[tuple[LegalChunk, float]]:
    if not tokenize(q):
        return []
    if limit is None:
        limit = recommend_limit(q)
    if limit <= 0:
        return []
    resolved_mode = (mode or settings.retrieval_mode or "bm25").strip().lower()
    if resolved_mode not in VALID_RETRIEVAL_MODES:
        raise ValueError(f"Chế độ truy xuất không hợp lệ: {resolved_mode}")

    chunks = load_search_candidates(db, doc_type, as_of, tax_type=tax_type, tax_period=tax_period,
                                    text=f"{q} {facts or ''}")
    if not chunks:
        return []
    lookup = {str(c.id): c for c in chunks}
    passages = _chunks_to_passages(chunks)
    bm25 = _get_retriever(passages)

    if resolved_mode == "bm25":
        hits = bm25.search(q, limit)
        return [(lookup[h["passage_id"]], h["score"]) for h in hits]

    # RFP Mục 6: khi lỗi model semantic/reranker, giữ truy xuất từ khóa có phân quyền thay vì sập dịch vụ.
    try:
        active_encoder = encoder if encoder is not None else _get_encoder()
        semantic = _get_semantic_retriever(db, passages, chunks, active_encoder)
        if resolved_mode == "semantic":
            hits = semantic.search(q, limit)
            return [(lookup[h["passage_id"]], h["score"]) for h in hits]

        from ai_engine.retrieval.hybrid import HybridRetriever

        active_reranker = None
        if resolved_mode == "hybrid_rerank":
            try:
                active_reranker = reranker if reranker is not None else _get_reranker()
            except Exception:
                from ai_engine.reranker.cross_encoder import FeatureReranker

                active_reranker = FeatureReranker()
        hybrid = HybridRetriever(bm25, semantic, reranker=active_reranker)
        hits = hybrid.search(q, limit, use_reranker=(resolved_mode == "hybrid_rerank"))
        return [(lookup[h["passage_id"]], h["score"]) for h in hits]
    except Exception:
        hits = bm25.search(q, limit)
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
        # Trạng thái riêng của đoạn (vd 1 Khoản bị sửa đổi) ưu tiên hơn trạng thái cả văn bản;
        # chưa ai ghi trạng thái thì tính từ ngày tại hôm nay (importer không tin status của parser)
        status=next((s for s in (chunk.status, doc.status) if s and s != STATUS_UNKNOWN), None)
        or date_status(chunk.effective_date or doc.effective_date, chunk.expiry_date or doc.expiry_date, date.today()),
        effective_date=chunk.effective_date or doc.effective_date, expiry_date=chunk.expiry_date or doc.expiry_date,
        snippet=chunk.content[:SNIPPET_LEN],
    )


def to_detail(chunk: LegalChunk) -> SourceDetail:
    doc = chunk.document
    return SourceDetail(**to_hit(chunk).model_dump(), content=chunk.content, article_title=chunk.article_title,
                        issuer=doc.issuer)
