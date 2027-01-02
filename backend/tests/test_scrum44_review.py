"""
tests/test_scrum44_review.py  –  CHUYÊN GIA PHÊ DUYỆT / TỪ CHỐI BẢN NHÁP + THÔNG TIN FILE WORD (lỗi UAT L1, L2, L3)
====================================================================================================================
Dùng model giả của test_ai_integration để có bản nháp thật đi qua guardrails.
"""
import io
from datetime import datetime

from docx import Document

from app.core.database import SessionLocal
from app.models import AuditLog, LegalChunk, LegalDocument
from tests.helpers import auth, grant
from tests.test_ai_integration import ai_wired  # noqa: F401  (fixture)

A, B = auth("alice", "thtax"), auth("bob", "other")
C = auth("carol", "thtax")  # chuyên viên tra cứu; alice (reviewer) duyệt -> không tự duyệt (SCRUM-55)
GOODS = {"goods_description": "Máy tính xách tay", "transaction_type": "Bán trong nước", "transaction_date": "2026-03"}


def _draft(client, submit=True):
    """carol tạo hồ sơ, tra cứu ra bản nháp, (mặc định) gửi thẩm định; alice được phân công thẩm định."""
    mid = client.post("/api/v1/matters", json={"title": "VAT máy tính", "client_name": "Công ty ABC",
                                               "tax_period": "2026"}, headers=C).json()["id"]
    r = client.post("/api/v1/research", headers=C, json={
        "matter_id": mid, "question": "Mức thuế suất 10% áp dụng cho hàng hóa nào?", "tax_type": "VAT",
        "material_facts": "Bán máy tính trong nước", "case_facts": GOODS})
    assert r.status_code == 201 and r.json()["research_result"]["status"] == "draft", r.text
    grant(mid, "alice", can_export=True)  # alice (reviewer) được phân công thẩm định + xuất báo cáo hồ sơ của carol
    hid = r.json()["history"]["id"]
    if submit:
        assert client.post(f"/api/v1/matters/{mid}/history/{hid}/submit", headers=C).status_code == 200
    return mid, hid


def _word(client, mid, hid):
    r = client.get(f"/api/v1/matters/{mid}/history/{hid}/export", headers=A)
    assert r.status_code == 200, r.text
    doc = Document(io.BytesIO(r.content))
    return "\n".join(p.text for p in doc.paragraphs), doc.sections[0].footer.paragraphs[0].text


def test_phe_duyet_ban_nhap_luu_nguoi_duyet_audit_va_word(ai_wired):  # noqa: F811
    client = ai_wired
    mid, hid = _draft(client)
    text, _ = _word(client, mid, hid)
    assert "DỰ THẢO - CHƯA ĐƯỢC CHUYÊN GIA PHÊ DUYỆT" in text
    # L2: báo cáo có câu hỏi, tên hồ sơ, kỳ thuế, thời điểm; không in UUID hồ sơ
    assert "Câu hỏi: Mức thuế suất 10%" in text and "Hồ sơ: VAT máy tính - Công ty ABC" in text
    assert "Kỳ tính thuế: 2026" in text and "Sắc thuế: VAT" in text and "(giờ Việt Nam)" in text
    assert mid not in text

    r = client.post(f"/api/v1/matters/{mid}/history/{hid}/review", headers=A,
                    json={"decision": "approved", "note": "  Đúng căn cứ  "})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["review_status"] == "approved" and body["reviewed_by"] == "alice"
    assert body["review_note"] == "Đúng căn cứ" and body["reviewed_at"]
    with SessionLocal() as db:
        assert db.query(AuditLog).filter_by(action="history.review", resource_id=hid).count() == 1

    text, footer = _word(client, mid, hid)
    assert "ĐÃ ĐƯỢC CHUYÊN GIA PHÊ DUYỆT" in text and "CHƯA ĐƯỢC" not in text
    assert "Người thẩm định: alice" in text and "Nhận xét: Đúng căn cứ" in text
    assert footer == "Đã được chuyên gia thẩm định"
    assert "Kết quả: Có trích dẫn nguồn" in text and "nháp" not in text.lower()
    # Đã thẩm định thì không duyệt lại / đổi quyết định
    again = client.post(f"/api/v1/matters/{mid}/history/{hid}/review", headers=A, json={"decision": "rejected", "note": "x"})
    assert again.status_code == 409


def test_tu_choi_bat_buoc_ly_do_va_hien_tren_word(ai_wired):  # noqa: F811
    client = ai_wired
    mid, hid = _draft(client)
    url = f"/api/v1/matters/{mid}/history/{hid}/review"
    assert client.post(url, headers=A, json={"decision": "rejected"}).status_code == 422
    assert client.post(url, headers=A, json={"decision": "rejected", "note": "   "}).status_code == 422
    assert client.post(url, headers=A, json={"decision": "ok"}).status_code == 422
    r = client.post(url, headers=A, json={"decision": "rejected", "note": "Thiếu Nghị định hướng dẫn, gọi 0912345678"})
    assert r.status_code == 200 and r.json()["review_status"] == "rejected"
    assert "0912345678" not in r.json()["review_note"]            # che dữ liệu cá nhân như câu hỏi
    text, _ = _word(client, mid, hid)
    assert "ĐÃ BỊ TỪ CHỐI" in text and "Lý do từ chối: Thiếu Nghị định" in text


def test_phe_duyet_kiem_tra_quyen_va_trang_thai(ai_wired):  # noqa: F811
    client = ai_wired
    mid, hid = _draft(client)
    url = f"/api/v1/matters/{mid}/history/{hid}/review"
    ok = {"decision": "approved"}
    assert client.post(url, json=ok).status_code == 401                       # chưa đăng nhập
    assert client.post(url, headers=B, json=ok).status_code == 403            # bob không phải reviewer
    other = client.post("/api/v1/matters", json={"title": "khác", "client_name": "c"}, headers=A).json()["id"]
    assert client.post(f"/api/v1/matters/{other}/history/{hid}/review", headers=A, json=ok).status_code == 404
    # lượt không phải bản nháp (lưu tay, không có kết quả 6 phần) -> 409
    manual = client.post(f"/api/v1/matters/{mid}/history", json={"question": "lưu tay"}, headers=A).json()["id"]
    assert client.post(f"/api/v1/matters/{mid}/history/{manual}/review", headers=A, json=ok).status_code == 409
    # hồ sơ đã lưu trữ chỉ được xem
    assert client.delete(f"/api/v1/matters/{mid}", headers=A).status_code == 200
    assert client.post(url, headers=A, json=ok).status_code == 409
    with SessionLocal() as db:
        assert db.query(AuditLog).filter_by(action="history.review").count() == 0


def test_canh_bao_ghi_ro_doan_chua_xac_dinh_hieu_luc(client):
    """L3: luật có hiệu lực giữa kỳ -> guardrails chặn; cảnh báo phải nói đoạn nào và vì sao."""
    with SessionLocal() as db:
        doc = LegalDocument(doc_code="109/2025/QH15", title="Luật Thuế TNCN", doc_type="LUAT", hierarchy_level=1,
                            effective_date=datetime(2026, 7, 1), source_url="https://vbpl.vn/109-2025-qh15")
        db.add(doc)
        db.flush()
        db.add(LegalChunk(doc_id=doc.id, article_number="10", clause_number="1", hierarchy_level=1,
                          citation_path="Khoản 1, Điều 10, 109/2025/QH15",
                          content="Khoản 1: Giảm trừ gia cảnh cho bản thân người nộp thuế."))
        db.commit()
    mid = client.post("/api/v1/matters", json={"title": "TNCN", "client_name": "c"}, headers=A).json()["id"]
    r = client.post("/api/v1/research", headers=A, json={"matter_id": mid, "tax_period": "2026",
                                                        "question": "Giảm trừ gia cảnh cho bản thân người nộp thuế"})
    assert r.status_code == 201, r.text
    assert r.json()["research_result"]["status"] != "draft"
    notes = [w for w in r.json()["history"]["warnings"] if w.startswith("Chưa xác định được hiệu lực")]
    assert notes and "Khoản 1, Điều 10, 109/2025/QH15" in notes[0] and "kỳ 2026" in notes[0]


def test_kt09_gui_ra_ngoai_chi_ban_da_duyet_dung_kenh_dung_nguoi_nhan(ai_wired):  # noqa: F811
    client = ai_wired
    mid, hid = _draft(client)
    word = f"/api/v1/matters/{mid}/history/{hid}/export"
    r = client.patch(f"/api/v1/matters/{mid}", headers=C, json={"allowed_recipients": [" KeToan@ABC.vn ", "ketoan@abc.vn"]})
    assert r.status_code == 200 and r.json()["allowed_recipients"] == ["ketoan@abc.vn"]
    out = {"channel": "email", "recipient": "ketoan@abc.vn"}
    assert client.get(word, headers=A, params=out).status_code == 409                      # chưa duyệt
    assert client.post(f"/api/v1/matters/{mid}/history/{hid}/review", headers=A,
                       json={"decision": "approved"}).status_code == 200
    assert client.get(word, headers=A, params={**out, "recipient": "la@gmail.com"}).status_code == 403   # người lạ
    assert client.get(word, headers=A, params={"channel": "email"}).status_code == 403                  # thiếu người nhận
    assert client.get(word, headers=A, params={**out, "channel": "zalo"}).status_code == 403            # kênh lạ
    assert client.get(word, headers=A, params={**out, "recipient": "KETOAN@abc.vn"}).status_code == 200
    assert client.get(word, headers=A).status_code == 200                                               # tải về nội bộ
    with SessionLocal() as db:
        logs = [l.detail for l in db.query(AuditLog).filter_by(action="history.export_docx", resource_id=hid).all()]
    assert {(d["channel"], d["recipient"]) for d in logs} == {("email", "ketoan@abc.vn"), ("tai_ve", None)}
    assert all(d["review_status"] == "approved" and d["version"] == 1 for d in logs)
