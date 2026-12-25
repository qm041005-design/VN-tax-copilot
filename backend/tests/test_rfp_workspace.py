"""
tests/test_rfp_workspace.py  –  LƯU TÌM KIẾM VÀ GHI CHÚ TRONG HỒ SƠ (RFP RES 08)
carol = chuyên viên tạo hồ sơ, alice = chuyên viên + thẩm định, dave = kiểm toán, bob = tổ chức khác.
"""
from app.core.database import SessionLocal
from app.models import AuditLog
from tests.helpers import auth, grant

A, B, C, D = auth("alice", "thtax"), auth("bob", "khac"), auth("carol", "thtax"), auth("dave", "thtax")


def _setup(client):
    mid = client.post("/api/v1/matters", headers=C, json={"title": "RES 08", "client_name": "X"}).json()["id"]
    hid = client.post(f"/api/v1/matters/{mid}/history", headers=C, json={"question": "Q"}).json()["id"]
    return mid, hid


def test_luu_tim_kiem_chay_lai_va_xoa(client):
    mid, _ = _setup(client)
    url = f"/api/v1/matters/{mid}/saved-searches"
    body = {"name": "VAT máy tính", "query": {"question": "Thuế suất máy tính, SĐT 0912345678?", "tax_type": "VAT",
                                               "tax_period": "2026-03", "research_as_of": "2026-03-15"}}
    r = client.post(url, headers=C, json=body)
    assert r.status_code == 201, r.text
    saved = r.json()
    assert saved["query"]["tax_type"] == "VAT" and "0912345678" not in saved["query"]["question"]   # đã che SĐT
    grant(mid, "dave")
    assert [s["name"] for s in client.get(url, headers=D).json()] == ["VAT máy tính"]   # kiểm toán xem được
    assert client.post(url, headers=D, json=body).status_code == 403                    # nhưng không lưu được
    assert client.get(url, headers=B).status_code == 404                                # tổ chức khác
    assert client.post(url, headers=C, json={"name": "", "query": {"question": "x"}}).status_code == 422
    # chạy lại: query dùng thẳng làm body của /research
    rerun = client.post("/api/v1/research", headers=C, json={"matter_id": mid, **saved["query"]})
    assert rerun.status_code == 201, rerun.text
    assert client.delete(f"{url}/{saved['id']}", headers=C).status_code == 204
    assert client.delete(f"{url}/{saved['id']}", headers=C).status_code == 404
    with SessionLocal() as db:
        acts = [l.action for l in db.query(AuditLog).filter(AuditLog.action.like("matter.search%")).all()]
    assert acts == ["matter.search_saved", "matter.search_deleted"]


def test_ghi_chu_theo_vai_tro_va_chi_tac_gia_duoc_xoa(client):
    mid, hid = _setup(client)
    url = f"/api/v1/matters/{mid}/history/{hid}/notes"
    assert client.post(url, headers=A, json={"text": "Xem thêm Điều 9"}).status_code == 404   # chưa được giao
    grant(mid, "alice")
    grant(mid, "dave")
    note = client.post(url, headers=A, json={"text": "Người thẩm định: xem thêm Điều 9"}).json()
    assert note["author"] == "alice"
    assert client.post(url, headers=C, json={"text": "Đã bổ sung"}).status_code == 201
    assert client.post(url, headers=D, json={"text": "kiểm toán ghi"}).status_code == 403     # chỉ xem
    assert client.post(url, headers=C, json={"text": "   "}).status_code == 422
    assert [n["author"] for n in client.get(url, headers=D).json()] == ["alice", "carol"]
    assert client.delete(f"{url}/{note['id']}", headers=C).status_code == 403                # không xóa của người khác
    assert client.delete(f"{url}/{note['id']}", headers=A).status_code == 204
    assert [n["author"] for n in client.get(url, headers=C).json()] == ["carol"]
    assert client.get(f"/api/v1/matters/{mid}/history/00000000-0000-0000-0000-000000000000/notes",
                      headers=C).status_code == 404
