"""
tests/test_scrum72_documents.py  –  TÀI LIỆU KHÁCH HÀNG THEO HỒ SƠ (SCRUM-72, RFP SEC 01 / SEC 03 / Annex A)
"""
import io
import zipfile

import pytest
from docx import Document
from pypdf import PdfWriter

from app.core.database import SessionLocal
from app.models import AuditLog, MatterDocument
from app.services import document_service
from tests.helpers import auth, grant
from tests.test_scrum55_admin import _admin

A, B, C, D = auth("alice", "thtax"), auth("bob", "other"), auth("carol", "thtax"), auth("dave", "thtax")


def docx(*lines: str) -> bytes:
    doc, out = Document(), io.BytesIO()
    for line in lines:
        doc.add_paragraph(line)
    doc.add_table(1, 2).rows[0].cells[1].text = "Doanh thu 5 tỷ"
    doc.save(out)
    return out.getvalue()


def pdf(password: str | None = None) -> bytes:
    writer, out = PdfWriter(), io.BytesIO()
    writer.add_blank_page(200, 200)  # như trang scan: không có lớp chữ
    if password:
        writer.encrypt(password)
    writer.write(out)
    return out.getvalue()


PDF_TEXT = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 300]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj\n"
            b"4 0 obj<</Length 44>>stream\nBT /F1 12 Tf 20 200 Td (Invoice 2026 ABC) Tj ET \nendstream endobj\n"
            b"5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\ntrailer<</Root 1 0 R>>\nstartxref\n0\n%%EOF")


def upload(client, mid, name, content, headers=C):
    return client.post(f"/api/v1/matters/{mid}/documents", headers=headers, files={"file": (name, content)})


def _matter(client, title="HS", headers=C):
    return client.post("/api/v1/matters", headers=headers, json={"title": title, "client_name": "Khách"}).json()["id"]


def _count():
    with SessionLocal() as db:
        return db.query(MatterDocument).count()


def test_tai_len_xem_tim_tai_ve_xoa_va_ghi_nhat_ky(client):
    mid = _matter(client)
    raw = docx("Công ty bán card đồ họa cho khách trong nước.")
    r = upload(client, mid, "..\\bi mat\\Hợp đồng số 1.DOCX", raw)
    assert r.status_code == 201, r.text
    doc = r.json()
    assert (doc["filename"], doc["kind"], doc["size"], doc["has_text"], doc["uploaded_by"]) == \
        ("Hợp đồng số 1.DOCX", "docx", len(raw), True, "carol")
    assert not {"content", "text", "tenant_id"} & set(doc)
    assert upload(client, mid, "invoice.pdf", PDF_TEXT).json()["has_text"] is True
    assert upload(client, mid, "scan.pdf", pdf()).json()["has_text"] is False   # bản scan: lưu được, chưa tìm được bên trong

    url = f"/api/v1/matters/{mid}/documents"
    assert [d["filename"] for d in client.get(url, headers=C).json()] == ["scan.pdf", "invoice.pdf", "Hợp đồng số 1.DOCX"]
    for q, name in (("card đồ họa", "Hợp đồng số 1.DOCX"), ("doanh thu", "Hợp đồng số 1.DOCX"), ("invoice 2026", "invoice.pdf")):
        assert [h["filename"] for h in client.get(f"{url}/search", headers=C, params={"q": q}).json()] == [name]
    got = client.get(f"{url}/{doc['id']}", headers=C)
    assert got.content == raw and got.headers["x-content-type-options"] == "nosniff"
    assert got.headers["content-disposition"].startswith("attachment; filename*=UTF-8''H%E1%BB%A3p")

    assert client.delete(f"{url}/{doc['id']}", headers=C).status_code == 204
    assert client.get(f"{url}/{doc['id']}", headers=C).status_code == 404 and _count() == 2
    assert client.get(f"{url}/search", headers=C, params={"q": "card đồ họa"}).json() == []
    with SessionLocal() as db:
        logs = db.query(AuditLog).filter(AuditLog.action.startswith("document.")).order_by(AuditLog.created_at).all()
        assert [l.action for l in logs] == ["document.upload"] * 3 + ["document.search"] * 3 + \
            ["document.download", "document.delete", "document.search"]
        assert {l.resource_id for l in logs} == {mid} and "card" not in str([l.detail for l in logs])


def test_quyen_theo_ho_so(client):
    """Q03, Q04, Q19: chưa được giao / công ty khác -> 404 ở mọi đường; kiểm toán, thẩm định đọc được, không ghi được."""
    mid, other = _matter(client), _matter(client, "Khác", A)
    did = upload(client, mid, "a.docx", docx("bí mật của khách")).json()["id"]
    url = f"/api/v1/matters/{mid}/documents"
    paths = [url, f"{url}/search?q=bí mật", f"{url}/{did}"]
    for who in (A, B, D, _admin(client)):
        assert [client.get(p, headers=who).status_code for p in paths] == [404] * 3
    assert [client.get(p).status_code for p in paths] == [401] * 3
    assert upload(client, mid, "b.docx", docx("x"), A).status_code == 404      # chuyên viên chưa được giao
    assert upload(client, mid, "b.docx", docx("x"), D).status_code == 403      # kiểm toán không tải lên
    assert client.post(url, files={"file": ("b.docx", b"x")}).status_code == 401
    # Mã tài liệu của hồ sơ khác ghép vào hồ sơ mình không lấy được
    mine = f"/api/v1/matters/{other}/documents/{did}"
    assert client.get(mine, headers=A).status_code == client.delete(mine, headers=A).status_code == 404

    grant(mid, "dave")
    grant(mid, "alice")
    assert [client.get(p, headers=D).status_code for p in paths] == [200] * 3
    assert client.delete(f"{url}/{did}", headers=D).status_code == 403
    assert client.delete(f"{url}/{did}", headers=A).status_code == 403          # không phải người tải lên / tạo hồ sơ
    hers = upload(client, mid, "alice.docx", docx("x"), A).json()["id"]
    assert client.delete(f"{url}/{hers}", headers=C).status_code == 204         # người tạo hồ sơ xóa được


def test_tim_kiem_khong_lan_ho_so_va_khong_vao_kho_luat(client):
    one, two = _matter(client, "1"), _matter(client, "2")
    upload(client, one, "1.docx", docx("Khách Alpha nhập khẩu thiết bị y tế"))
    upload(client, two, "2.docx", docx("Khách Beta nhập khẩu thiết bị y tế"))
    hits = client.get(f"/api/v1/matters/{one}/documents/search?q=nhập khẩu thiết bị", headers=C).json()
    assert [h["filename"] for h in hits] == ["1.docx"]
    assert client.get("/api/v1/sources/search?q=nhập khẩu thiết bị y tế", headers=C).json() == []


def _zip(**files) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return out.getvalue()


@pytest.mark.parametrize("name,content,code", [
    ("a.exe", b"MZ", 415), ("khong-duoi", b"%PDF-", 415), ("a.docm", b"PK", 415),
    ("rong.pdf", b"", 422), ("gia.pdf", b"MZ day la exe", 422), ("doi-duoi.docx", PDF_TEXT, 422),
    ("hong.pdf", b"%PDF-1.4 hong", 422), ("khoa.pdf", pdf("matkhau"), 422),
    ("zip.docx", _zip(a="b"), 422), ("bom.docx", _zip(a=b"0" * (101 * 1024 * 1024)), 422),
], ids=lambda v: v if isinstance(v, str) else "")
def test_tep_khong_hop_le_bi_chan_va_khong_luu(client, name, content, code):
    assert upload(client, _matter(client), name, content).status_code == code
    assert _count() == 0


def test_docx_co_macro_bi_chan(client):
    raw = io.BytesIO(docx("x"))
    with zipfile.ZipFile(raw, "a") as z:
        z.writestr("word/vbaProject.bin", b"macro")
    assert upload(client, _matter(client), "macro.docx", raw.getvalue()).status_code == 422 and _count() == 0


def test_gioi_han_dung_luong_va_so_tep(client, monkeypatch):
    mid = _matter(client)
    assert upload(client, mid, "to.pdf", b"%PDF-" + b"0" * document_service.MAX_BYTES).status_code == 413
    assert upload(client, mid, "rat-to.pdf", b"0" * (document_service.MAX_BYTES + 20_000)).status_code == 413
    assert client.post(f"/api/v1/matters/{mid}/documents", headers=C, files={"khac": ("a.pdf", b"x")}).status_code == 422
    assert client.post(f"/api/v1/matters/{mid}/documents", headers=C, content=iter([b"x"])).status_code == 411
    monkeypatch.setattr(document_service, "MAX_PER_MATTER", 1)
    assert [upload(client, mid, "a.docx", docx("x")).status_code for _ in range(2)] == [201, 409]


def test_ho_so_luu_tru_hoac_bi_giu_thi_khong_xoa_duoc(client):
    mid = _matter(client)
    did = upload(client, mid, "a.docx", docx("x")).json()["id"]
    url, hold = f"/api/v1/matters/{mid}/documents", f"/api/v1/admin/matters/{mid}/legal-hold"
    adm = _admin(client)
    client.put(hold, headers=adm, json={"hold": True})
    assert client.delete(f"{url}/{did}", headers=C).status_code == 409
    client.put(hold, headers=adm, json={"hold": False})
    client.delete(f"/api/v1/matters/{mid}", headers=C)
    assert client.delete(f"{url}/{did}", headers=C).status_code == upload(client, mid, "b.docx", docx("x")).status_code == 409
    assert client.get(f"{url}/{did}", headers=C).status_code == 200


def test_chi_tiet_ho_so_tra_quyen_xuat_cua_nguoi_goi(client):
    """Giao diện bật nút Word / PDF / JSON theo từng hồ sơ (SCRUM69-FE-03)."""
    mid = _matter(client)
    grant(mid, "alice", can_export=True)
    grant(mid, "dave")
    flags = {who: tuple(client.get(f"/api/v1/matters/{mid}", headers=h).json()[k] for k in ("can_export", "can_export_json"))
             for who, h in (("carol", C), ("alice", A), ("dave", D), ("admin", _admin(client)))}
    assert flags == {"carol": (True, True), "alice": (True, False), "dave": (False, False), "admin": (False, False)}
