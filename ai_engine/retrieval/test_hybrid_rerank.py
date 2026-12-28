"""Deterministic unit tests for SemanticRetriever, HybridRetriever, Rerankers, and pgvector helpers."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np

from ai_engine.reranker.cross_encoder import FastEmbedCrossEncoderReranker, FeatureReranker
from ai_engine.retrieval.bm25 import BM25Retriever
from ai_engine.retrieval.hybrid import HybridRetriever
from ai_engine.retrieval.pgvector_store import vector_literal
from ai_engine.retrieval.semantic import DiskVectorCache, SemanticRetriever


class KeywordConceptEncoder:
    """Fast deterministic mock encoder mapping Vietnamese tax concepts into a 4D space."""

    model_name = "mock-vietnamese-tax-4d"

    def __init__(self):
        self.passage_calls = 0

    @staticmethod
    def _embed_one(text: str) -> np.ndarray:
        lower = text.casefold()
        # Axes: [export_vat_refund, cit_small_rate, pit_home_exemption, invoice_timing]
        vec = np.array([
            float(any(k in lower for k in ("xuất khẩu", "nước ngoài", "hoàn thuế", "0%", "vat"))),
            float(any(k in lower for k in ("3 tỷ", "03 tỷ", "15%", "nhỏ", "doanh thu năm"))),
            float(any(k in lower for k in ("nhà ở duy nhất", "bán nhà", "chuyển nhượng nhà ở", "miễn thuế"))),
            float(any(k in lower for k in ("hóa đơn", "thời điểm lập", "chuyển giao quyền sở hữu"))),
        ], dtype=np.float32)
        if np.linalg.norm(vec) == 0:
            vec = np.array([0.05, 0.05, 0.05, 0.05], dtype=np.float32)
        # Deliberately return unnormalized magnitude to verify L2 normalization in SemanticRetriever.
        return vec * 5.0

    def encode_passages(self, texts):
        self.passage_calls += len(texts)
        return np.vstack([self._embed_one(t) for t in texts])

    def encode_query(self, text: str) -> np.ndarray:
        return self._embed_one(text)


class AdversarialEncoder:
    """Deliberately ranks the wrong document #1 semantically to test exact legal anchor locking."""

    model_name = "adversarial-2d"

    def encode_passages(self, texts):
        return np.array(
            [[1.0, 0.0] if "WRONG_DOC" in t else [0.0, 1.0] for t in texts],
            dtype=np.float32,
        )

    def encode_query(self, text: str) -> np.ndarray:
        return np.array([1.0, 0.0], dtype=np.float32)


class TestHybridAndRerank(unittest.TestCase):
    def setUp(self):
        self.passages = [
            dict(
                passage_id="vat-export",
                legal_identifier="48/2024/QH15",
                article_number="9",
                clause_number="1",
                point_letter="a",
                citation_path="Điểm a, Khoản 1, Điều 9, 48/2024/QH15",
                hierarchy_level=1,
                text="Mức thuế suất 0% áp dụng đối với hàng hóa, dịch vụ xuất khẩu.",
            ),
            dict(
                passage_id="cit-15",
                legal_identifier="67/2025/QH15",
                article_number="10",
                clause_number="2",
                point_letter="",
                citation_path="Khoản 2, Điều 10, 67/2025/QH15",
                hierarchy_level=1,
                text="Thuế suất 15% áp dụng đối với doanh nghiệp có tổng doanh thu năm không quá 03 tỷ đồng.",
            ),
            dict(
                passage_id="pit-home",
                legal_identifier="109/2025/QH15",
                article_number="4",
                clause_number="2",
                point_letter="",
                citation_path="Khoản 2, Điều 4, 109/2025/QH15",
                hierarchy_level=1,
                text="Thu nhập từ chuyển nhượng nhà ở, quyền sử dụng đất ở của cá nhân chỉ có một nhà ở duy nhất tại Việt Nam.",
            ),
            dict(
                passage_id="inv-time",
                legal_identifier="123/2020/NĐ-CP",
                article_number="9",
                clause_number="1",
                point_letter="",
                citation_path="Khoản 1, Điều 9, 123/2020/NĐ-CP",
                hierarchy_level=2,
                text="Thời điểm lập hóa đơn đối với bán hàng hóa là thời điểm chuyển giao quyền sở hữu.",
            ),
        ]

    def test_semantic_retriever_l2_normalizes_and_uses_disk_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = DiskVectorCache(Path(tmp) / "vectors.npz")
            enc1 = KeywordConceptEncoder()
            sem1 = SemanticRetriever(self.passages, enc1, vector_cache=cache)
            self.assertEqual(enc1.passage_calls, len(self.passages))
            hits = sem1.search("Bán hàng ra nước ngoài đóng VAT bao nhiêu?", limit=2)
            self.assertEqual(hits[0]["passage_id"], "vat-export")
            self.assertLessEqual(hits[0]["score"], 1.0001)

            # Second instance with fresh cache object loads from disk with 0 re-encodings.
            enc2 = KeywordConceptEncoder()
            sem2 = SemanticRetriever(self.passages, enc2, vector_cache=DiskVectorCache(Path(tmp) / "vectors.npz"))
            self.assertEqual(enc2.passage_calls, 0)
            self.assertEqual(sem2.search("Bán hàng ra nước ngoài đóng VAT bao nhiêu?", limit=1)[0]["passage_id"], "vat-export")

    def test_hybrid_recovers_paraphrase_that_bm25_misses(self):
        # Paraphrased colloquial Vietnamese with zero overlapping keywords with "vat-export"
        query = "gửi sản phẩm ra nước ngoài"
        bm25 = BM25Retriever(self.passages)
        self.assertEqual(bm25.search(query, limit=2), [])

        sem = SemanticRetriever(self.passages, KeywordConceptEncoder())
        hybrid = HybridRetriever(bm25, sem, reranker=FeatureReranker())
        hits_hybrid = hybrid.search(query, limit=2, use_reranker=False)
        hits_rerank = hybrid.search(query, limit=2, use_reranker=True)
        self.assertEqual(hits_hybrid[0]["passage_id"], "vat-export")
        self.assertEqual(hits_hybrid[0]["retrieval_mode"], "hybrid")
        self.assertEqual(hits_rerank[0]["passage_id"], "vat-export")
        self.assertEqual(hits_rerank[0]["retrieval_mode"], "hybrid_rerank")

    def test_exact_legal_anchor_beats_adversarial_semantic_and_reranker(self):
        passages = [
            dict(
                passage_id="wrong",
                legal_identifier="26/2015/TT-BTC",
                article_number="1",
                clause_number="1",
                point_letter="a",
                hierarchy_level=3,
                text="WRONG_DOC nội dung nhiễu không phải Điều 9 Luật 48.",
            ),
            dict(
                passage_id="exact",
                legal_identifier="48/2024/QH15",
                article_number="9",
                clause_number="1",
                point_letter="a",
                hierarchy_level=1,
                text="Mức thuế suất 0% áp dụng đối với hàng hóa xuất khẩu.",
            ),
        ]
        bm25 = BM25Retriever(passages)
        sem = SemanticRetriever(passages, AdversarialEncoder())
        ce = FastEmbedCrossEncoderReranker()
        mock_model = MagicMock()
        mock_model.rerank.return_value = [3.5, -2.0]  # Deliberately favors "wrong"
        ce._model = mock_model

        hybrid = HybridRetriever(bm25, sem, reranker=ce)
        query = "điểm a khoản 1 Điều 9 Luật 48/2024/QH15"
        self.assertEqual(hybrid.search(query, limit=2, use_reranker=False)[0]["passage_id"], "exact")
        self.assertEqual(hybrid.search(query, limit=2, use_reranker=True)[0]["passage_id"], "exact")

    def test_feature_reranker_prefers_higher_normative_hierarchy_on_tie(self):
        cands = [
            dict(
                passage_id="circular",
                legal_identifier="26/2015/TT-BTC",
                article_number="1",
                clause_number="1",
                point_letter="",
                hierarchy_level=3,
                text="Khấu trừ thuế giá trị gia tăng đầu vào khi mua nguyên liệu.",
                bm25_score=10.0,
                semantic_score=0.8,
                rrf_score=0.015,
            ),
            dict(
                passage_id="law",
                legal_identifier="48/2024/QH15",
                article_number="14",
                clause_number="1",
                point_letter="",
                hierarchy_level=1,
                text="Khấu trừ thuế giá trị gia tăng đầu vào khi mua nguyên liệu.",
                bm25_score=10.0,
                semantic_score=0.8,
                rrf_score=0.015,
            ),
        ]
        reranked = FeatureReranker().rerank("khấu trừ thuế giá trị gia tăng đầu vào", cands, limit=2)
        self.assertEqual(reranked[0]["passage_id"], "law")

    def test_pgvector_literal_formatting(self):
        self.assertEqual(vector_literal(np.array([0.5, -0.25], dtype=np.float32)), "[0.5, -0.25]")


if __name__ == "__main__":
    unittest.main()
