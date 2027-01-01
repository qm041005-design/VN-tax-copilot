"""Cross-encoder and legal-feature rerankers for Vietnamese tax RAG (RFP M AI 01).

Preserves exact legal document/clause/point anchors (RFP RES 02) and Vietnamese
legal hierarchy (1 Luật > 2 Nghị định > 3 Thông tư > 4 Công văn, RFP RES 04)
while leveraging multilingual cross-encoder relevance scoring on CPU via ONNX.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Protocol, Sequence

from ai_engine.retrieval.bm25 import (
    ANCHOR_PATTERNS,
    canonical_identifier,
    matching_anchor_depth,
    plain_text,
    query_references,
    tokenize,
)
from ai_engine.retrieval.semantic import resolve_model_cache_dir

DEFAULT_RERANKER_MODEL = "BAAI/bge-reranker-v2-m3-int8"


class BaseReranker(Protocol):
    model_name: str

    def rerank(self, query: str, candidates: Sequence[dict], limit: int = 10) -> list[dict]:
        ...


def _sigmoid(value: float) -> float:
    if value >= 0:
        z = math.exp(-min(value, 60.0))
        return 1.0 / (1.0 + z)
    z = math.exp(max(value, -60.0))
    return z / (1.0 + z)


def _candidate_text(candidate: dict, *, max_chars: int = 1200) -> str:
    parts = [
        str(candidate.get("legal_identifier") or "").strip(),
        str(candidate.get("citation_path") or "").strip(),
        str(candidate.get("article_title") or "").strip(),
        str(candidate.get("text") or "").strip(),
    ]
    joined = " ".join(part for part in parts if part)
    return joined[:max_chars] if max_chars and len(joined) > max_chars else joined


def _anchor_lock_tier(
    query: str,
    candidates: Sequence[dict],
) -> tuple[list[tuple[bool, int]], bool]:
    """Compute exact structural match tiers so cross-encoders never override exact citations."""
    identifiers, anchors = query_references(query)
    if not identifiers and not anchors:
        return [(False, 0)] * len(candidates), False

    cand_ids = {canonical_identifier(str(c.get("legal_identifier") or "")) for c in candidates}
    matched_ids = cand_ids & identifiers
    allow_anchor_without_doc = not identifiers or not matched_ids

    tiers: list[tuple[bool, int]] = []
    for c in candidates:
        doc_id = canonical_identifier(str(c.get("legal_identifier") or ""))
        doc_match = doc_id in identifiers
        depth = 0
        if anchors and (doc_match or allow_anchor_without_doc):
            ref = {
                field: str(c.get(field) or "").strip().casefold()
                for field in ANCHOR_PATTERNS
            }
            depth = matching_anchor_depth(ref, anchors)
        tiers.append((doc_match, depth))
    return tiers, bool(matched_ids or anchors)


def _hierarchy_bonus(candidate: dict) -> float:
    """Gentle tie-breaker favoring higher Vietnamese normative authority (RES 04)."""
    try:
        level = int(candidate.get("hierarchy_level") or 5)
    except (TypeError, ValueError):
        level = 5
    # 1 Luật (+0.05) > 2 Nghị định (+0.03) > 3 Thông tư (+0.015) > 4 Công văn (0.0)
    return {1: 0.05, 2: 0.03, 3: 0.015, 4: 0.0}.get(level, 0.0)


class FeatureReranker:
    """Zero-dependency deterministic reranker combining lexical, semantic, anchor, and hierarchy signals."""

    def __init__(self, *, model_name: str = "legal-feature-reranker-v1"):
        self.model_name = model_name

    def rerank(self, query: str, candidates: Sequence[dict], limit: int = 10) -> list[dict]:
        if not candidates or limit <= 0:
            return []
        tiers, lock_anchors = _anchor_lock_tier(query, candidates)
        query_tokens = tokenize(query)
        query_set = set(query_tokens)
        query_bigrams = set(zip(query_tokens, query_tokens[1:])) if len(query_tokens) > 1 else set()

        max_bm25 = max((float(c.get("bm25_score") or 0.0) for c in candidates), default=0.0) or 1.0
        max_rrf = max((float(c.get("rrf_score") or 0.0) for c in candidates), default=0.0) or 1.0

        scored: list[tuple[tuple, int, float]] = []
        for idx, cand in enumerate(candidates):
            bm25_norm = max(0.0, float(cand.get("bm25_score") or 0.0)) / max_bm25
            sem_norm = max(0.0, float(cand.get("semantic_score") or 0.0))
            rrf_norm = max(0.0, float(cand.get("rrf_score") or 0.0)) / max_rrf

            cand_tokens = tokenize(_candidate_text(cand))
            cand_set = set(cand_tokens)
            overlap = (len(query_set & cand_set) / len(query_set)) if query_set else 0.0
            bigram_overlap = (
                len(query_bigrams & set(zip(cand_tokens, cand_tokens[1:]))) / len(query_bigrams)
                if query_bigrams else 0.0
            )
            score = (
                0.35 * rrf_norm
                + 0.25 * sem_norm
                + 0.15 * bm25_norm
                + 0.12 * overlap
                + 0.08 * bigram_overlap
                + _hierarchy_bonus(cand)
            )
            doc_match, depth = tiers[idx]
            tier_key = (doc_match, depth) if lock_anchors else (False, 0)
            scored.append(((*tier_key, score), idx, score))

        scored.sort(key=lambda item: (-int(item[0][0]), -item[0][1], -item[0][2], item[1]))
        results = []
        for _, idx, score in scored[:limit]:
            results.append({
                **candidates[idx],
                "score": float(score),
                "rerank_score": float(score),
                "reranker_model": self.model_name,
                "retrieval_mode": "hybrid_rerank",
            })
        return results


class FastEmbedCrossEncoderReranker:
    """Multilingual ONNX Cross-Encoder reranker (default BAAI/bge-reranker-v2-m3-int8)."""

    def __init__(
        self,
        model_name: str = DEFAULT_RERANKER_MODEL,
        *,
        cache_dir: str | Path | None = None,
        local_files_only: bool = False,
        hierarchy_weight: float = 0.04,
        rrf_weight: float = 0.15,
        batch_size: int = 4,
        max_chars: int = 700,
    ):
        self.model_name = model_name
        self.cache_dir = resolve_model_cache_dir(cache_dir)
        self.local_files_only = local_files_only
        self.hierarchy_weight = hierarchy_weight
        self.rrf_weight = rrf_weight
        self.batch_size = max(1, int(batch_size))
        self.max_chars = max_chars
        self._model = None

    def _ensure_model(self):
        if self._model is None:
            from fastembed.rerank.cross_encoder import TextCrossEncoder

            kwargs: dict[str, object] = {"model_name": self.model_name}
            if self.cache_dir is not None:
                kwargs["cache_dir"] = str(self.cache_dir)
            if self.local_files_only:
                kwargs["local_files_only"] = True
            self._model = TextCrossEncoder(**kwargs)
        return self._model

    def rerank(self, query: str, candidates: Sequence[dict], limit: int = 10) -> list[dict]:
        if not candidates or limit <= 0:
            return []
        model = self._ensure_model()
        docs = [_candidate_text(c, max_chars=self.max_chars) for c in candidates]
        raw_scores: list[float] = []
        for start in range(0, len(docs), self.batch_size):
            batch = docs[start : start + self.batch_size]
            raw_scores.extend(float(s) for s in model.rerank(query, batch, batch_size=self.batch_size))
        tiers, lock_anchors = _anchor_lock_tier(query, candidates)
        max_rrf = max((float(c.get("rrf_score") or 0.0) for c in candidates), default=0.0) or 1.0
        min_raw, max_raw = min(raw_scores), max(raw_scores)
        span = max_raw - min_raw

        scored: list[tuple[tuple, int, float, float]] = []
        for idx, (cand, raw) in enumerate(zip(candidates, raw_scores, strict=True)):
            # Min-max normalize cross-encoder logits within the candidate set so shifted
            # INT8 logit ranges stay well-calibrated against RRF and hierarchy weights.
            ce_norm = (raw - min_raw) / span if span > 1e-9 else _sigmoid(raw)
            rrf_norm = max(0.0, float(cand.get("rrf_score") or 0.0)) / max_rrf
            h_bonus = (_hierarchy_bonus(cand) / 0.05) * self.hierarchy_weight
            blended = (1.0 - self.rrf_weight) * ce_norm + self.rrf_weight * rrf_norm + h_bonus
            doc_match, depth = tiers[idx]
            tier_key = (doc_match, depth) if lock_anchors else (False, 0)
            scored.append(((*tier_key, blended), idx, blended, raw))

        scored.sort(key=lambda item: (-int(item[0][0]), -item[0][1], -item[0][2], item[1]))
        results = []
        for _, idx, blended, raw in scored[:limit]:
            results.append({
                **candidates[idx],
                "score": float(blended),
                "rerank_score": float(blended),
                "cross_encoder_logit": float(raw),
                "reranker_model": self.model_name,
                "retrieval_mode": "hybrid_rerank",
            })
        return results
