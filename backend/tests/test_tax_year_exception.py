"""
tests/test_tax_year_exception.py  –  NGOẠI LỆ "ÁP DỤNG TỪ KỲ TÍNH THUẾ NĂM X" (SCRUM-63 + SCRUM-67)
====================================================================================================
Luật giả lập hiệu lực chung 01/07/2026, riêng tiền lương / kinh doanh của cá nhân cư trú áp dụng từ kỳ thuế 2026
(giống khoản 2 Điều 29 Luật 109/2025/QH15). Không gọi AI thật.
"""
from datetime import date

import pytest

from app.core.database import SessionLocal
from app.services.guarded_research_service import exception_notes, research_from_rows, unresolved_sources
from app.services.legal_ingestion_service import ingest_legal_document
from app.services.legal_metadata import in_scope
from app.services.source_service import search
from scripts.import_legal_document import snapshot_payloads
from tests.helpers import auth

SCOPE = "Thu nhập từ kinh doanh, từ tiền lương, tiền công của cá nhân cư trú"
WAGE = "Thuế với tiền lương của cá nhân cư trú"


def _doc(code, effective, expiry=None, chunk_effective=None):
    return {"doc_code": code, "title": code, "doc_type": "LUAT", "hierarchy_level": 1, "tax_types": ["TNCN"],
            "effective_date": effective, "expiry_date": expiry, "version": "1.0", "chunks": [
                {"article_number": n, "citation_path": f"Điều {n}, {code}", "effective_date": eff,
                 "content": "Thuế với tiền lương, chuyển nhượng, thu nhập của cá nhân cư trú."}
                for n, eff in (("1", effective), ("2", chunk_effective or effective))]}


@pytest.fixture()
def laws(client):
    snapshot = {"documents": [_doc("LUAT-MOI", "2026-07-01", chunk_effective="2026-09-01"),
                              _doc("LUAT-CU", "2013-10-01", expiry="2026-07-01")],
                "legal_metadata": {
                    "LUAT-MOI": {"legal_relations": [{"type": "THAY_THE"}], "applicability": [
                        {"source_provision": "Khoản 2 Điều 29", "scope": SCOPE, "first_tax_year": 2026}]},
                    "LUAT-CU": {"applicability": [{"source_provision": "Điều 10", "scope": "x", "tax_year": 2025}]}}}
    for payload in snapshot_payloads(snapshot, "2026-12-24"):
        with SessionLocal.begin() as db:
            ingest_legal_document(db, payload)
    return client


def _found(q, **k):
    with SessionLocal() as db:
        return {c.citation_path for c, _ in search(db, q, **k)}


NEW, NEW_OWN_DATE = "Điều 1, LUAT-MOI", "Điều 2, LUAT-MOI"


def test_tim_tien_luong_dau_nam_2026_ra_luat_moi(laws):
    found = _found(WAGE, tax_period="2026-03", tax_type="PIT")
    assert NEW in found and NEW_OWN_DATE not in found                          # đoạn có ngày riêng thì giữ ngày riêng
    assert NEW in _found(WAGE, tax_period="2026-Q1") and NEW in _found(WAGE, tax_period="2026-08")
    assert NEW not in _found(WAGE, tax_period="2025-12")                       # trước kỳ thuế đầu tiên
    assert NEW not in _found(WAGE, as_of=date(2026, 3, 1))                     # không có kỳ thuế thì không suy đoán
    assert NEW not in _found("Thuế chuyển nhượng của cá nhân cư trú", tax_period="2026-03")
    assert NEW not in _found(WAGE, tax_period="2026-03", facts="Người này là cá nhân không cư trú")


def test_guardrails_nhan_trang_thai_va_ngay_dung_pham_vi(laws):
    def passages(q, period):
        seen = {}
        with SessionLocal() as db:
            rows = [(c, s) for c, s in search(db, WAGE, tax_period="2026") if c.document.doc_code == "LUAT-MOI"]
            research_from_rows(q, rows, tax_period=period, material_facts="Giả lập",
                               assess=lambda safe: seen.update({p["dieu"]: p for p in safe.passages}) or [])
            return seen, unresolved_sources(rows, question=q, tax_period=period), exception_notes(q, rows, tax_period=period)

    seen, unresolved, notes = passages("Thuế với tiền lương", "2026-03")  # không ghi "cư trú": guardrails sẽ hỏi lại dữ kiện trước
    assert seen["1"]["status"] == "CON_HIEU_LUC" and seen["1"]["effective_date"][:10] == "2026-01-01"
    assert seen["1"]["document_effective_date"][:10] == "2026-07-01"           # vẫn phân biệt ngày hiệu lực chung
    assert seen["2"]["status"] == "CHUA_CO_HIEU_LUC" and unresolved == [NEW_OWN_DATE]
    assert len(notes) == 1 and "01/07/2026" in notes[0] and "năm 2026" in notes[0] and "Khoản 2 Điều 29" in notes[0]
    seen, unresolved, notes = passages("Thuế chuyển nhượng", "2026-03")
    assert seen["1"]["status"] == "CHUA_CO_HIEU_LUC" and NEW in unresolved and notes == []


def test_api_research_bao_ro_ngoai_le(laws):
    a = auth("alice", "thtax")
    mid = laws.post("/api/v1/matters", json={"title": "TNCN", "client_name": "ABC"}, headers=a).json()["id"]
    r = laws.post("/api/v1/research", headers=a, json={"matter_id": mid, "question": WAGE, "tax_type": "PIT",
                                                       "tax_period": "2026-03"})
    assert r.status_code == 201, r.text
    assert "LUAT-MOI" in {s["legal_identifier"] for s in r.json()["sources"]}
    assert any("áp dụng từ kỳ tính thuế năm 2026" in w for w in r.json()["history"]["warnings"])


@pytest.mark.parametrize("scope,text,expected", [
    (SCOPE, "Lương tháng 3/2026 nộp thuế thế nào", True), (SCOPE, "hộ kinh doanh", True),
    (SCOPE, "tiền lương và chuyển nhượng nhà", False), (SCOPE, "số lượng, lương thực", False),
    (SCOPE, "tiền lương của người không phải là cá nhân cư trú", False),
    ("Thuế thu nhập doanh nghiệp", "chi phí được trừ", True), ("Phạm vi lạ", "tiền lương", False)])
def test_pham_vi(scope, text, expected):
    assert in_scope(scope, text) is expected
