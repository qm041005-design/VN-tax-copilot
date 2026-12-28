"""Hybrid legal retriever: BM25 + Dense Semantic (RRF) + Optional Cross-Encoder Reranking.

Implements RFP RES 02 & M AI 01:
- Combines exact Vietnamese legal keyword/identifier/anchor matching (BM25Retriever)
  with multilingual dense semantic retrieval (SemanticRetriever) via Reciprocal Rank
  Fusion (RRF).
- Preserves exact legal identifiers, clause/point anchors, and authoritative
  multi-clause provision coverage so semantic similarity never breaks pinpoint
  citation lookup.
- Supports optional cross-encoder reranking over top fused candidates.
"""
from __future__ import annotations

from typing import Sequence

from ai_engine.reranker.cross_encoder import BaseReranker
from ai_engine.retrieval.bm25 import (
    ANCHOR_PATTERNS,
    BM25Retriever,
    canonical_identifier,
    matching_anchor_depth,
    query_references,
)
from ai_engine.retrieval.semantic import SemanticRetriever


class HybridRetriever:
    """Legal-aware RRF hybrid retriever with optional reranking stage."""

    def __init__(
        self,
        bm25: BM25Retriever,
        semantic: SemanticRetriever | None = None,
        *,
        reranker: BaseReranker | None = None,
        bm25_weight: float = 0.62,
        semantic_weight: float = 0.38,
        rrf_k: int = 15,
        candidate_multiplier: int = 4,
        min_candidate_pool: int = 40,
        rerank_pool: int = 10,
    ):
        self.bm25 = bm25
        self.semantic = semantic
        self.reranker = reranker
        self.bm25_weight = bm25_weight
        self.semantic_weight = semantic_weight
        self.rrf_k = rrf_k
        self.candidate_multiplier = candidate_multiplier
        self.min_candidate_pool = min_candidate_pool
        self.rerank_pool = rerank_pool
        self._by_id = {str(p.get("passage_id")): p for p in bm25.passages}

    def _anchor_profile(
        self,
        query: str,
        candidates: Sequence[dict],
    ) -> tuple[dict[str, tuple[bool, int]], bool]:
        identifiers, anchors = query_references(query)
        if not identifiers and not anchors:
            return {}, False
        cand_ids = {
            canonical_identifier(str(c.get("legal_identifier") or ""))
            for c in candidates
        }
        matched_ids = cand_ids & identifiers
        allow_anchor_without_doc = not identifiers or not matched_ids

        tiers: dict[str, tuple[bool, int]] = {}
        for c in candidates:
            pid = str(c.get("passage_id"))
            doc_id = canonical_identifier(str(c.get("legal_identifier") or ""))
            doc_match = doc_id in identifiers
            depth = 0
            if anchors and (doc_match or allow_anchor_without_doc):
                ref = {
                    field: str(c.get(field) or "").strip().casefold()
                    for field in ANCHOR_PATTERNS
                }
                depth = matching_anchor_depth(ref, anchors)
            tiers[pid] = (doc_match, depth)
        return tiers, bool(matched_ids or anchors)

    def search(
        self,
        query: str,
        limit: int = 10,
        *,
        use_reranker: bool | None = None,
    ) -> list[dict]:
        if not query or not query.strip() or limit <= 0:
            return []

        apply_reranker = (self.reranker is not None) if use_reranker is None else (
            bool(use_reranker) and self.reranker is not None
        )
        pool = max(limit * self.candidate_multiplier, self.min_candidate_pool)

        # Broad multi-clause legal condition queries rely on BM25's authoritative
        # clause-interleaved coverage so later clauses (K3/K4/Pđ) are not crowded out.
        if self.bm25._needs_provision_coverage(query):
            bm25_coverage = self.bm25.search(query, limit=limit)
            if bm25_coverage:
                # Enrich with semantic scores if available while preserving coverage order.
                sem_scores: dict[str, tuple[int, float]] = {}
                if self.semantic is not None:
                    for rank, hit in enumerate(self.semantic.search(query, limit=pool), start=1):
                        sem_scores[str(hit["passage_id"])] = (rank, float(hit["score"]))
                mode = "hybrid_rerank" if apply_reranker else "hybrid"
                enriched = []
                for rank, hit in enumerate(bm25_coverage, start=1):
                    pid = str(hit["passage_id"])
                    s_rank, s_score = sem_scores.get(pid, (None, 0.0))
                    rrf = self.bm25_weight / (self.rrf_k + rank) + (
                        self.semantic_weight / (self.rrf_k + s_rank) if s_rank is not None else 0.0
                    )
                    enriched.append({
                        **hit,
                        "bm25_rank": rank,
                        "bm25_score": float(hit["score"]),
                        "semantic_rank": s_rank,
                        "semantic_score": float(s_score),
                        "rrf_score": float(rrf),
                        "retrieval_mode": mode,
                    })
                return enriched

        bm25_hits = self.bm25.search(query, limit=pool)
        sem_hits = self.semantic.search(query, limit=pool) if self.semantic is not None else []
        if not bm25_hits and not sem_hits:
            return []

        if not sem_hits:
            return [
                {
                    **hit,
                    "bm25_rank": rank,
                    "bm25_score": float(hit["score"]),
                    "semantic_rank": None,
                    "semantic_score": 0.0,
                    "rrf_score": self.bm25_weight / (self.rrf_k + rank),
                    "retrieval_mode": "bm25_fallback",
                }
                for rank, hit in enumerate(bm25_hits[:limit], start=1)
            ]

        bm25_map: dict[str, tuple[int, float, dict]] = {
            str(hit["passage_id"]): (rank, float(hit["score"]), hit)
            for rank, hit in enumerate(bm25_hits, start=1)
        }
        sem_map: dict[str, tuple[int, float, dict]] = {
            str(hit["passage_id"]): (rank, float(hit["score"]), hit)
            for rank, hit in enumerate(sem_hits, start=1)
        }

        union_ids: list[str] = list(dict.fromkeys([*bm25_map.keys(), *sem_map.keys()]))
        union_passages = [
            (bm25_map[pid][2] if pid in bm25_map else sem_map[pid][2])
            for pid in union_ids
        ]
        tiers, lock_anchors = self._anchor_profile(query, union_passages)

        fused: list[tuple[tuple, dict]] = []
        for idx, pid in enumerate(union_ids):
            b_rank, b_score, b_hit = bm25_map.get(pid, (None, 0.0, None))
            s_rank, s_score, s_hit = sem_map.get(pid, (None, 0.0, None))
            rrf = (
                (self.bm25_weight / (self.rrf_k + b_rank) if b_rank is not None else 0.0)
                + (self.semantic_weight / (self.rrf_k + s_rank) if s_rank is not None else 0.0)
            )
            base_passage = self._by_id.get(pid) or b_hit or s_hit
            doc_match, depth = tiers.get(pid, (False, 0)) if lock_anchors else (False, 0)
            item = {
                **base_passage,
                "score": float(rrf),
                "bm25_rank": b_rank,
                "bm25_score": float(b_score),
                "semantic_rank": s_rank,
                "semantic_score": float(s_score),
                "rrf_score": float(rrf),
                "retrieval_mode": "hybrid",
            }
            sort_key = (int(doc_match), depth, rrf, -idx)
            fused.append((sort_key, item))

        fused.sort(key=lambda pair: pair[0], reverse=True)
        fused_items = [item for _, item in fused]

        if apply_reranker and self.reranker is not None:
            rerank_k = max(limit, min(self.rerank_pool, len(fused_items)))
            return self.reranker.rerank(query, fused_items[:rerank_k], limit=limit)

        return fused_items[:limit]
