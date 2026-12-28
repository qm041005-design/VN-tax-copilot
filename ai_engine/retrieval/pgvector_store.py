"""PostgreSQL pgvector storage for authorized legal chunk embeddings (RFP M AI 01).

Stores vectors in a dedicated table `legal_chunk_embeddings` (leaving `legal_chunks`
untouched for schema parity with data_pipeline/registry/models.py). All vector
queries require explicit pre-filtered `authorized_chunk_ids` so permission and
temporal applicability filters are strictly applied BEFORE similarity ranking
(RFP Annex A).
"""
from __future__ import annotations

import json
from typing import Iterable, Sequence

import numpy as np
from sqlalchemy import text
from sqlalchemy.orm import Session


def vector_literal(vector: np.ndarray | Sequence[float]) -> str:
    arr = np.asarray(vector, dtype=np.float32).reshape(-1)
    return json.dumps([float(x) for x in arr.tolist()], allow_nan=False)


def ensure_pgvector_schema(db: Session, *, dim: int = 384) -> None:
    """Create pgvector extension, embedding table, and cosine HNSW index on PostgreSQL."""
    if db.bind is None or db.bind.dialect.name != "postgresql":
        return
    db.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    db.execute(text(f"""
        CREATE TABLE IF NOT EXISTS legal_chunk_embeddings (
            chunk_id INTEGER NOT NULL REFERENCES legal_chunks(id) ON DELETE CASCADE,
            model_name VARCHAR(150) NOT NULL,
            content_hash VARCHAR(64) NOT NULL,
            embedding vector({int(dim)}) NOT NULL,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (chunk_id, model_name)
        )
    """))
    db.execute(text("""
        CREATE INDEX IF NOT EXISTS ix_legal_chunk_embeddings_model
        ON legal_chunk_embeddings (model_name)
    """))
    db.execute(text("""
        CREATE INDEX IF NOT EXISTS ix_legal_chunk_embeddings_cosine
        ON legal_chunk_embeddings USING hnsw (embedding vector_cosine_ops)
    """))


def upsert_chunk_embeddings(
    db: Session,
    model_name: str,
    rows: Iterable[tuple[int, str, np.ndarray]],
) -> int:
    """Idempotently upsert (chunk_id, content_hash, vector) rows into PostgreSQL."""
    if db.bind is None or db.bind.dialect.name != "postgresql":
        raise RuntimeError("pgvector upsert requires a PostgreSQL database session")
    stmt = text("""
        INSERT INTO legal_chunk_embeddings (chunk_id, model_name, content_hash, embedding, updated_at)
        VALUES (:chunk_id, :model_name, :content_hash, CAST(:embedding AS vector), CURRENT_TIMESTAMP)
        ON CONFLICT (chunk_id, model_name) DO UPDATE SET
            content_hash = EXCLUDED.content_hash,
            embedding = EXCLUDED.embedding,
            updated_at = CURRENT_TIMESTAMP
        WHERE legal_chunk_embeddings.content_hash <> EXCLUDED.content_hash
    """)
    count = 0
    for chunk_id, content_hash, vec in rows:
        db.execute(stmt, {
            "chunk_id": int(chunk_id),
            "model_name": model_name,
            "content_hash": content_hash,
            "embedding": vector_literal(vec),
        })
        count += 1
    return count


def load_pgvector_embeddings(
    db: Session,
    model_name: str,
    authorized_chunk_ids: Sequence[int],
) -> dict[str, np.ndarray]:
    """Fetch stored vectors for pre-authorized chunk IDs from PostgreSQL."""
    if (
        not authorized_chunk_ids
        or db.bind is None
        or db.bind.dialect.name != "postgresql"
    ):
        return {}
    has_table = db.execute(
        text("SELECT to_regclass('public.legal_chunk_embeddings')")
    ).scalar()
    if not has_table:
        return {}
    rows = db.execute(
        text("""
            SELECT chunk_id, embedding::text
            FROM legal_chunk_embeddings
            WHERE model_name = :model_name
              AND chunk_id = ANY(:chunk_ids)
        """),
        {"model_name": model_name, "chunk_ids": [int(cid) for cid in authorized_chunk_ids]},
    ).fetchall()
    result: dict[str, np.ndarray] = {}
    for chunk_id, vec_text in rows:
        result[str(chunk_id)] = np.asarray(json.loads(vec_text), dtype=np.float32)
    return result


def search_pgvector_authorized(
    db: Session,
    model_name: str,
    query_vector: np.ndarray,
    authorized_chunk_ids: Sequence[int],
    limit: int = 40,
) -> list[tuple[int, float]]:
    """Run cosine similarity search restricted strictly to `authorized_chunk_ids`."""
    if (
        not authorized_chunk_ids
        or limit <= 0
        or db.bind is None
        or db.bind.dialect.name != "postgresql"
    ):
        return []
    rows = db.execute(
        text("""
            SELECT chunk_id, 1.0 - (embedding <=> CAST(:qvec AS vector)) AS cosine_similarity
            FROM legal_chunk_embeddings
            WHERE model_name = :model_name
              AND chunk_id = ANY(:chunk_ids)
            ORDER BY embedding <=> CAST(:qvec AS vector), chunk_id
            LIMIT :limit
        """),
        {
            "model_name": model_name,
            "chunk_ids": [int(cid) for cid in authorized_chunk_ids],
            "qvec": vector_literal(query_vector),
            "limit": int(limit),
        },
    ).fetchall()
    return [(int(chunk_id), float(sim)) for chunk_id, sim in rows]
