"""CLI để lập chỉ mục vector ngữ nghĩa cho toàn bộ legal_chunks (RFP M AI 01).

Hỗ trợ cả hai đích:
- PostgreSQL (pgvector): ghi thẳng vào bảng `legal_chunk_embeddings` (migration 014).
- Cache đĩa cục bộ (.npz): dùng cho SQLite / chạy thử offline khi chưa bật Docker PG.

Ví dụ:
    PYTHONPATH=. python -m backend.scripts.index_chunk_embeddings
    PYTHONPATH=. python -m backend.scripts.index_chunk_embeddings --cache-file data_pipeline/local_data/vector_cache.npz
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import select
from sqlalchemy.orm import Session, contains_eager

from ai_engine.retrieval.pgvector_store import ensure_pgvector_schema, upsert_chunk_embeddings
from ai_engine.retrieval.semantic import (
    DEFAULT_EMBEDDING_MODEL,
    DiskVectorCache,
    FastEmbedEncoder,
    passage_embedding_text,
)
from app.core.config import settings
from app.core.database import SessionLocal
from app.models import LegalChunk
from app.services.source_service import _chunks_to_passages


def _hash(model_name: str, text: str) -> str:
    return hashlib.sha256(f"{model_name}\0{text}".encode("utf-8")).hexdigest()[:24]


def main() -> None:
    parser = argparse.ArgumentParser(description="Index legal_chunks semantic embeddings")
    parser.add_argument("--model", default=settings.retrieval_embedding_model or DEFAULT_EMBEDDING_MODEL)
    parser.add_argument("--cache-dir", default=settings.retrieval_model_cache_dir or None)
    parser.add_argument("--cache-file", default=settings.retrieval_vector_cache_path or None)
    args = parser.parse_args()

    encoder = FastEmbedEncoder(model_name=args.model, cache_dir=args.cache_dir)
    with SessionLocal() as db:
        chunks = list(
            db.scalars(
                select(LegalChunk)
                .join(LegalChunk.document)
                .options(contains_eager(LegalChunk.document))
                .order_by(LegalChunk.id)
            ).all()
        )
        passages = _chunks_to_passages(chunks)
        texts = [passage_embedding_text(p) for p in passages]
        hashes = [_hash(args.model, text) for text in texts]
        vectors = encoder.encode_passages(texts)

        summary = {
            "model": args.model,
            "chunks_indexed": len(chunks),
            "embedding_dim": int(vectors.shape[1]) if vectors.size else 0,
            "targets": [],
        }

        if db.bind is not None and db.bind.dialect.name == "postgresql":
            ensure_pgvector_schema(db, dim=summary["embedding_dim"] or 384)
            rows = [
                (chunk.id, content_hash, vectors[idx])
                for idx, (chunk, content_hash) in enumerate(zip(chunks, hashes, strict=True))
            ]
            upsert_chunk_embeddings(db, args.model, rows)
            db.commit()
            summary["targets"].append("postgresql:legal_chunk_embeddings")

        if args.cache_file:
            cache = DiskVectorCache(args.cache_file)
            cache.put_many({h: vectors[idx] for idx, h in enumerate(hashes)})
            summary["targets"].append(f"disk:{args.cache_file}")

    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
