"""Dense semantic retrieval for Vietnamese tax legal passages (RFP RES 02 / M AI 01).

Runs locally via FastEmbed ONNX (no external API calls, keeping data on-premise
for RFP VN 04 compliance) with optional disk embedding cache keyed by passage
content hash so warm startup and filtered queries remain fast.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Protocol, Sequence

import numpy as np

DEFAULT_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


class EmbeddingEncoder(Protocol):
    model_name: str

    def encode_passages(self, texts: Sequence[str]) -> np.ndarray:
        """Return a 2D float32 array of shape (len(texts), dim)."""
        ...

    def encode_query(self, text: str) -> np.ndarray:
        """Return a 1D float32 array of shape (dim,)."""
        ...


def resolve_model_cache_dir(cache_dir: str | Path | None = None) -> Path | None:
    if cache_dir:
        return Path(cache_dir)
    env_dir = (os.getenv("RETRIEVAL_MODEL_CACHE_DIR") or "").strip()
    if env_dir:
        return Path(env_dir)
    repo_root = Path(__file__).resolve().parents[2]
    sibling = repo_root.parent / "VN-tax-model-cache"
    if sibling.is_dir():
        return sibling
    return None


def _l2_normalize_matrix(vectors: np.ndarray) -> np.ndarray:
    arr = np.asarray(vectors, dtype=np.float32)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    if arr.size == 0:
        return arr
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    norms = np.where(norms > 1e-12, norms, 1.0)
    return arr / norms


def _l2_normalize_vector(vector: np.ndarray) -> np.ndarray:
    arr = np.asarray(vector, dtype=np.float32).reshape(-1)
    norm = float(np.linalg.norm(arr))
    return arr / norm if norm > 1e-12 else arr


def passage_embedding_text(passage: dict) -> str:
    parts = [
        str(passage.get("legal_identifier") or "").strip(),
        str(passage.get("citation_path") or "").strip(),
        str(passage.get("article_title") or "").strip(),
        str(passage.get("text") or "").strip(),
    ]
    return " ".join(part for part in parts if part)


def _content_hash(model_name: str, text: str) -> str:
    return hashlib.sha256(f"{model_name}\0{text}".encode("utf-8")).hexdigest()[:24]


class FastEmbedEncoder:
    """Lazy-loading local ONNX multilingual encoder powered by fastembed."""

    def __init__(
        self,
        model_name: str = DEFAULT_EMBEDDING_MODEL,
        *,
        cache_dir: str | Path | None = None,
        local_files_only: bool = False,
    ):
        self.model_name = model_name
        self.cache_dir = resolve_model_cache_dir(cache_dir)
        self.local_files_only = local_files_only
        self._model = None

    def _ensure_model(self):
        if self._model is None:
            from fastembed import TextEmbedding

            kwargs: dict[str, object] = {"model_name": self.model_name}
            if self.cache_dir is not None:
                kwargs["cache_dir"] = str(self.cache_dir)
            if self.local_files_only:
                kwargs["local_files_only"] = True
            self._model = TextEmbedding(**kwargs)
        return self._model

    def encode_passages(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, 0), dtype=np.float32)
        model = self._ensure_model()
        vectors = list(model.embed(list(texts)))
        return _l2_normalize_matrix(np.vstack(vectors))

    def encode_query(self, text: str) -> np.ndarray:
        model = self._ensure_model()
        vector = next(model.embed([text]))
        return _l2_normalize_vector(vector)


class DiskVectorCache:
    """Content-addressed float32 embedding cache stored in a local .npz file."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._entries: dict[str, np.ndarray] = {}
        self._loaded = False

    def _load(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        if not self.path.is_file():
            return
        try:
            with np.load(self.path, allow_pickle=False) as data:
                keys = data["keys"]
                vectors = data["vectors"]
                for key, vec in zip(keys, vectors, strict=True):
                    self._entries[str(key)] = np.asarray(vec, dtype=np.float32)
        except Exception:
            self._entries.clear()

    def get(self, key: str) -> np.ndarray | None:
        self._load()
        return self._entries.get(key)

    def put_many(self, items: dict[str, np.ndarray]) -> None:
        self._load()
        if not items:
            return
        self._entries.update(items)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        keys = np.array(list(self._entries.keys()), dtype=str)
        vectors = np.vstack([self._entries[k] for k in keys]).astype(np.float32)
        tmp_path = self.path.with_suffix(".tmp.npz")
        np.savez(tmp_path, keys=keys, vectors=vectors)
        tmp_path.replace(self.path)


class SemanticRetriever:
    """Cosine-similarity dense retriever over authorized legal passages."""

    def __init__(
        self,
        passages: list[dict],
        encoder: EmbeddingEncoder,
        *,
        vector_cache: DiskVectorCache | None = None,
        precomputed_embeddings: dict[str, np.ndarray] | None = None,
    ):
        self.passages = [p.copy() for p in passages]
        self.encoder = encoder
        self.vector_cache = vector_cache
        self.embeddings = self._build_matrix(precomputed_embeddings or {})

    def _build_matrix(self, precomputed: dict[str, np.ndarray]) -> np.ndarray:
        if not self.passages:
            return np.empty((0, 0), dtype=np.float32)

        ordered_vectors: list[np.ndarray | None] = [None] * len(self.passages)
        missing_indices: list[int] = []
        missing_texts: list[str] = []
        missing_hashes: list[str] = []

        for idx, passage in enumerate(self.passages):
            pid = str(passage.get("passage_id") or "")
            if pid and pid in precomputed:
                ordered_vectors[idx] = _l2_normalize_vector(precomputed[pid])
                continue
            text = passage_embedding_text(passage)
            key = _content_hash(self.encoder.model_name, text)
            cached = self.vector_cache.get(key) if self.vector_cache is not None else None
            if cached is not None:
                ordered_vectors[idx] = _l2_normalize_vector(cached)
            else:
                missing_indices.append(idx)
                missing_texts.append(text)
                missing_hashes.append(key)

        if missing_texts:
            encoded = _l2_normalize_matrix(self.encoder.encode_passages(missing_texts))
            to_cache: dict[str, np.ndarray] = {}
            for pos, orig_idx in enumerate(missing_indices):
                vec = encoded[pos]
                ordered_vectors[orig_idx] = vec
                to_cache[missing_hashes[pos]] = vec
            if self.vector_cache is not None:
                self.vector_cache.put_many(to_cache)

        return np.vstack([v for v in ordered_vectors if v is not None]).astype(np.float32)

    def search(self, query: str, limit: int = 10) -> list[dict]:
        if not self.passages or not query or not query.strip() or limit <= 0:
            return []
        query_vec = _l2_normalize_vector(self.encoder.encode_query(query))
        if query_vec.size == 0 or self.embeddings.size == 0:
            return []
        scores = self.embeddings @ query_vec
        k = min(limit, len(self.passages))
        # Deterministic tie-breaking by passage index for equal float scores.
        ranked = sorted(
            range(len(self.passages)),
            key=lambda idx: (-float(scores[idx]), idx),
        )[:k]
        return [
            {
                **self.passages[idx],
                "score": float(scores[idx]),
                "semantic_score": float(scores[idx]),
                "retrieval_mode": "semantic",
            }
            for idx in ranked
        ]
