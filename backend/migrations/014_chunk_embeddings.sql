-- Migration 014 (RFP M AI 01 / RES 02): Bảng lưu vector ngữ nghĩa cho đoạn luật (pgvector).
-- Tách bảng riêng khỏi legal_chunks để giữ nguyên 100% schema đồng bộ với data_pipeline/registry/models.py.
-- Yêu cầu image pgvector/pgvector:pg16 (đã cấu hình trong docker-compose.yml).

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS legal_chunk_embeddings (
    chunk_id INTEGER NOT NULL REFERENCES legal_chunks(id) ON DELETE CASCADE,
    model_name VARCHAR(150) NOT NULL,
    content_hash VARCHAR(64) NOT NULL,
    embedding vector(384) NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (chunk_id, model_name)
);

CREATE INDEX IF NOT EXISTS ix_legal_chunk_embeddings_model
    ON legal_chunk_embeddings (model_name);

CREATE INDEX IF NOT EXISTS ix_legal_chunk_embeddings_cosine
    ON legal_chunk_embeddings USING hnsw (embedding vector_cosine_ops);
