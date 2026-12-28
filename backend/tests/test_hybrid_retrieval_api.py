"""Integration tests for RFP RES 02 / M AI 01 hybrid + reranker backend API wiring."""
from __future__ import annotations

import numpy as np

from app.core.database import SessionLocal
from app.services import source_service
from app.services.legal_ingestion_service import ingest_legal_document
from scripts.import_legal_document import snapshot_payloads
from tests.helpers import auth


class FakeEncoder:
    model_name = "test-fake-encoder"

    def encode_passages(self, texts):
        vecs = []
        for t in texts:
            low = t.casefold()
            vecs.append([
                1.0 if "xuất khẩu" in low else 0.0,
                1.0 if "219/2013" in low else 0.0,
                0.1,
            ])
        return np.asarray(vecs, dtype=np.float32)

    def encode_query(self, text: str):
        low = text.casefold()
        return np.asarray([
            1.0 if ("nước ngoài" in low or "xuất khẩu" in low) else 0.0,
            0.0,
            0.1,
        ], dtype=np.float32)


class BrokenEncoder:
    model_name = "broken-encoder"

    def encode_passages(self, texts):
        raise RuntimeError("simulated model outage")

    def encode_query(self, text: str):
        raise RuntimeError("simulated model outage")


def _seed_docs():
    source_service._RETRIEVER_CACHE.clear()
    source_service._SEMANTIC_CACHE.clear()
    snapshot = {
        "documents": [
            {
                "doc_code": "48/2024/QH15",
                "title": "Luật Thuế GTGT 2024",
                "doc_type": "LUAT",
                "hierarchy_level": 1,
                "tax_types": ["GTGT"],
                "effective_date": "2025-07-01",
                "expiry_date": None,
                "version": "1.0",
                "chunks": [
                    {
                        "article_number": "9",
                        "clause_number": "1",
                        "point_letter": "a",
                        "citation_path": "Điểm a, Khoản 1, Điều 9, 48/2024/QH15",
                        "content": "Mức thuế suất 0% áp dụng đối với hàng hóa, dịch vụ xuất khẩu.",
                    }
                ],
            },
            {
                "doc_code": "219/2013/TT-BTC",
                "title": "Thông tư 219/2013/TT-BTC",
                "doc_type": "THONG_TU",
                "hierarchy_level": 3,
                "tax_types": ["GTGT"],
                "effective_date": "2014-01-01",
                "expiry_date": "2025-07-01",
                "version": "1.0",
                "chunks": [
                    {
                        "article_number": "9",
                        "clause_number": "1",
                        "point_letter": "a",
                        "citation_path": "Điểm a, Khoản 1, Điều 9, 219/2013/TT-BTC",
                        "content": "Thuế suất 0% áp dụng đối với hàng hóa xuất khẩu theo quy định cũ.",
                    }
                ],
            },
        ]
    }
    for payload in snapshot_payloads(snapshot, "2026-12-28"):
        with SessionLocal.begin() as db:
            ingest_legal_document(db, payload)


def test_sources_search_supports_hybrid_modes_and_pre_retrieval_temporal_filter(client, monkeypatch):
    _seed_docs()
    monkeypatch.setattr(source_service, "_get_encoder", lambda: FakeEncoder())
    from ai_engine.reranker.cross_encoder import FeatureReranker

    monkeypatch.setattr(source_service, "_get_reranker", lambda: FeatureReranker())
    headers = auth("alice", "thtax")

    # Paraphrased query ("gửi sản phẩm ra nước ngoài") has zero keyword overlap with "hàng hóa, dịch vụ xuất khẩu"
    bm25_resp = client.get(
        "/api/v1/sources/search",
        params={"q": "gửi sản phẩm ra nước ngoài", "tax_type": "VAT", "tax_period": "2025-08", "mode": "bm25"},
        headers=headers,
    )
    assert bm25_resp.status_code == 200
    assert bm25_resp.json() == []

    for mode in ("semantic", "hybrid", "hybrid_rerank"):
        resp = client.get(
            "/api/v1/sources/search",
            params={"q": "gửi sản phẩm ra nước ngoài", "tax_type": "VAT", "tax_period": "2025-08", "mode": mode},
            headers=headers,
        )
        assert resp.status_code == 200, resp.text
        hits = resp.json()
        assert len(hits) == 1
        # Expired 219/2013/TT-BTC MUST be excluded BEFORE semantic/hybrid ranking!
        assert hits[0]["legal_identifier"] == "48/2024/QH15"


def test_hybrid_gracefully_falls_back_to_bm25_on_model_outage(client, monkeypatch):
    _seed_docs()
    monkeypatch.setattr(source_service, "_get_encoder", lambda: BrokenEncoder())
    headers = auth("alice", "thtax")

    resp = client.get(
        "/api/v1/sources/search",
        params={"q": "hàng hóa xuất khẩu", "tax_type": "VAT", "tax_period": "2025-08", "mode": "hybrid_rerank"},
        headers=headers,
    )
    assert resp.status_code == 200
    hits = resp.json()
    assert len(hits) == 1
    assert hits[0]["legal_identifier"] == "48/2024/QH15"


def test_invalid_retrieval_mode_returns_422(client):
    headers = auth("alice", "thtax")
    resp = client.get("/api/v1/sources/search", params={"q": "thuế", "mode": "invalid_mode"}, headers=headers)
    assert resp.status_code == 422
