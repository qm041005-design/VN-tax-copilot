"""Integration tests for SCRUM-68 retrieval sync, adaptive limits, cache, and tax-year exceptions."""
from app.core.database import SessionLocal
from app.models import LegalChunk
from app.services import source_service
from app.services.legal_ingestion_service import ingest_legal_document
from scripts.import_legal_document import snapshot_payloads
from tests.helpers import auth


def _sample_snapshot() -> dict:
    vat_chunks = [
        {"article_number": "14", "clause_number": "1", "point_letter": pt,
         "citation_path": f"Điểm {pt}, Khoản 1, Điều 14, 48/2024/QH15",
         "content": f"Nguyên tắc khấu trừ thuế GTGT đầu vào điểm {pt} khi mua hàng hóa phục vụ sản xuất kinh doanh."}
        for pt in ("a", "b", "c", "d", "đ", "e", "g")
    ] + [
        {"article_number": "14", "clause_number": "2", "point_letter": "a",
         "citation_path": "Điểm a, Khoản 2, Điều 14, 48/2024/QH15",
         "content": "Điều kiện khấu trừ thuế GTGT đầu vào: có hóa đơn giá trị gia tăng mua hàng hóa, dịch vụ."},
        {"article_number": "14", "clause_number": "2", "point_letter": "b",
         "citation_path": "Điểm b, Khoản 2, Điều 14, 48/2024/QH15",
         "content": "Điều kiện khấu trừ thuế GTGT đầu vào: có chứng từ thanh toán không dùng tiền mặt."},
        {"article_number": "14", "clause_number": "2", "point_letter": "c",
         "citation_path": "Điểm c, Khoản 2, Điều 14, 48/2024/QH15",
         "content": "Điều kiện khấu trừ thuế GTGT đầu vào đối với hàng hóa xuất khẩu có hợp đồng và tờ khai."},
        {"article_number": "14", "clause_number": "3",
         "citation_path": "Khoản 3, Điều 14, 48/2024/QH15",
         "content": "Cơ sở kinh doanh không đáp ứng quy định về khấu trừ thuế tại khoản 1 và khoản 2 Điều này."},
        {"article_number": "14", "clause_number": "4",
         "citation_path": "Khoản 4, Điều 14, 48/2024/QH15",
         "content": "Chính phủ quy định chi tiết Điều này về khấu trừ thuế GTGT đầu vào."},
        {"article_number": "9", "clause_number": "1", "point_letter": "a",
         "citation_path": "Điểm a, Khoản 1, Điều 9, 48/2024/QH15",
         "content": "Mức thuế suất 0% áp dụng đối với hàng hóa, dịch vụ xuất khẩu theo Luật Thuế GTGT."},
    ]
    pit_chunks = [
        {"article_number": "29", "clause_number": "1",
         "citation_path": "Khoản 1, Điều 29, 109/2025/QH15",
         "content": "Luật này có hiệu lực thi hành từ ngày 01 tháng 7 năm 2026, trừ quy định tại khoản 2 Điều này."},
        {"article_number": "29", "clause_number": "2",
         "citation_path": "Khoản 2, Điều 29, 109/2025/QH15",
         "content": "Quy định liên quan đến thu nhập từ kinh doanh, từ tiền lương, tiền công của cá nhân cư trú áp dụng từ kỳ tính thuế năm 2026."},
    ]
    return {
        "documents": [
            {
                "doc_code": "48/2024/QH15",
                "title": "Luật Thuế giá trị gia tăng 2024",
                "doc_type": "LUAT",
                "hierarchy_level": 1,
                "tax_types": ["GTGT"],
                "effective_date": "2025-07-01",
                "expiry_date": None,
                "version": "1.0",
                "chunks": vat_chunks,
            },
            {
                "doc_code": "109/2025/QH15",
                "title": "Luật Thuế thu nhập cá nhân 2025",
                "doc_type": "LUAT",
                "hierarchy_level": 1,
                "tax_types": ["TNCN"],
                "effective_date": "2026-07-01",
                "expiry_date": None,
                "version": "1.0",
                "chunks": pit_chunks,
            },
        ],
        "legal_metadata": {
            "109/2025/QH15": {
                "applicability": [
                    {
                        "source_provision": "Khoản 2 Điều 29",
                        "scope": "Thu nhập từ kinh doanh, từ tiền lương, tiền công của cá nhân cư trú",
                        "first_tax_year": 2026,
                    }
                ]
            }
        },
    }


def _seed():
    source_service._RETRIEVER_CACHE.clear()
    for payload in snapshot_payloads(_sample_snapshot(), "2026-12-25"):
        with SessionLocal.begin() as db:
            ingest_legal_document(db, payload)


def test_sources_search_adaptive_and_default_limit(client):
    _seed()
    headers = auth("alice", "thtax")

    # Default limit remains 10 for backwards compatibility
    default_resp = client.get(
        "/api/v1/sources/search",
        params={"q": "khấu trừ thuế GTGT đầu vào", "tax_type": "VAT", "tax_period": "2025-08"},
        headers=headers,
    )
    assert default_resp.status_code == 200
    assert len(default_resp.json()) == 10

    # Adaptive=true narrows targeted queries to 5 and widens broad condition queries to 10
    narrow_resp = client.get(
        "/api/v1/sources/search",
        params={
            "q": "Các nhóm hàng hóa tại điểm a khoản 1 Điều 9 Luật 48/2024/QH15 là những nhóm nào?",
            "tax_type": "VAT",
            "adaptive": "true",
        },
        headers=headers,
    )
    assert narrow_resp.status_code == 200
    narrow_hits = narrow_resp.json()
    assert len(narrow_hits) == 5
    assert narrow_hits[0]["citation_path"] == "Điểm a, Khoản 1, Điều 9, 48/2024/QH15"

    broad_resp = client.get(
        "/api/v1/sources/search",
        params={
            "q": "Doanh nghiệp mua nguyên liệu cần kiểm tra những điều kiện nào để được khấu trừ thuế GTGT đầu vào?",
            "tax_type": "VAT",
            "tax_period": "2025-08",
            "adaptive": "true",
        },
        headers=headers,
    )
    assert broad_resp.status_code == 200
    broad_hits = broad_resp.json()
    assert len(broad_hits) == 10
    top5_paths = {hit["citation_path"] for hit in broad_hits[:5]}
    assert {
        "Điểm a, Khoản 2, Điều 14, 48/2024/QH15",
        "Điểm b, Khoản 2, Điều 14, 48/2024/QH15",
        "Điểm a, Khoản 1, Điều 14, 48/2024/QH15",
        "Khoản 3, Điều 14, 48/2024/QH15",
        "Khoản 4, Điều 14, 48/2024/QH15",
    } <= top5_paths


def test_research_uses_material_facts_and_tax_year_exception(client):
    _seed()
    headers = auth("alice", "thtax")
    matter_id = client.post(
        "/api/v1/matters",
        json={"title": "PIT 2026-03", "client_name": "Acme"},
        headers=headers,
    ).json()["id"]

    # Resident salary in 2026-03 triggers 109/2025/QH15 early applicability exception
    res_resident = client.post(
        "/api/v1/research",
        headers=headers,
        json={
            "matter_id": matter_id,
            "question": "Thuế TNCN tiền lương tháng 3/2026 áp dụng theo quy định nào?",
            "material_facts": "Cá nhân cư trú có thu nhập từ tiền lương, tiền công.",
            "tax_type": "PIT",
            "tax_period": "2026-03",
        },
    )
    assert res_resident.status_code == 201, res_resident.text
    body = res_resident.json()
    assert "109/2025/QH15" in {s["legal_identifier"] for s in body["sources"]}
    assert any("áp dụng từ kỳ tính thuế năm 2026" in w for w in body["history"]["warnings"])

    # Non-resident in material_facts blocks the resident-only early applicability exception
    res_non_resident = client.post(
        "/api/v1/research",
        headers=headers,
        json={
            "matter_id": matter_id,
            "question": "Thuế TNCN tiền lương tháng 3/2026 áp dụng theo quy định nào?",
            "material_facts": "Cá nhân không cư trú tại Việt Nam.",
            "tax_type": "PIT",
            "tax_period": "2026-03",
        },
    )
    assert res_non_resident.status_code == 201, res_non_resident.text
    assert "109/2025/QH15" not in {s["legal_identifier"] for s in res_non_resident.json()["sources"]}


def test_retriever_cache_invalidates_after_chunk_edit(client):
    _seed()
    with SessionLocal() as db:
        first = source_service.search(db, "xyzsentinelcache999", tax_type="VAT")
        assert first == []

    with SessionLocal.begin() as db:
        chunk = db.query(LegalChunk).filter(LegalChunk.article_number == "9").first()
        assert chunk is not None
        chunk.content = chunk.content + " xyzsentinelcache999"

    with SessionLocal() as db:
        second = source_service.search(db, "xyzsentinelcache999", tax_type="VAT")
        assert len(second) == 1
        assert second[0][0].article_number == "9"
