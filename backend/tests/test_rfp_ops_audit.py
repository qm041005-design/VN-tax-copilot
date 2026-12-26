"""
tests/test_rfp_ops_audit.py  –  NHẬT KÝ TỪ CHỐI QUYỀN + GIỚI HẠN LƯỢT TRA CỨU (RFP SEC 04, DAT 04, OPS 01, ARC 03)
"""
import uuid

from app.core.config import settings
from app.core.database import SessionLocal
from app.models import AuditLog
from tests.helpers import auth

C, D = auth("carol", "thtax"), auth("dave", "thtax")


def _matter(client):
    return client.post("/api/v1/matters", headers=C, json={"title": "Ops", "client_name": "X"}).json()["id"]


def test_bi_tu_choi_quyen_duoc_ghi_nhat_ky(client):
    assert client.post("/api/v1/matters", headers=D, json={"title": "t", "client_name": "c"}).status_code == 403
    assert client.get("/api/v1/admin/users", headers=C).status_code == 403
    long_path = f"/api/v1/matters/{uuid.uuid4()}/history/{uuid.uuid4()}/submit"
    assert client.post(long_path, headers=D).status_code == 403
    assert client.get("/api/v1/admin/users").status_code == 401          # chưa đăng nhập: không ghi (không biết là ai)
    with SessionLocal() as db:
        rows = db.query(AuditLog).filter_by(action="access.denied").all()
        got = {(r.actor, r.detail["request"]) for r in rows}
        assert all(len(r.resource_id) <= 64 for r in rows)               # quá độ dài cột thì PostgreSQL không ghi được dòng này
        assert all(r.detail.get("request_id") and r.detail.get("reason") for r in rows)
    assert got == {("dave", "POST /api/v1/matters"), ("carol", "GET /api/v1/admin/users"),
                   ("dave", f"POST {long_path}")}


def test_gioi_han_luot_tra_cuu_moi_gio(client, monkeypatch):
    monkeypatch.setattr(settings, "research_quota_per_hour", 2)
    mid = _matter(client)
    body = {"matter_id": mid, "question": "Thuế suất GTGT phổ thông là bao nhiêu?"}
    assert [client.post("/api/v1/research", headers=C, json=body).status_code for _ in range(2)] == [201, 201]
    r = client.post("/api/v1/research", headers=C, json=body)
    assert r.status_code == 429 and r.headers["Retry-After"]
    assert len(client.get(f"/api/v1/matters/{mid}/history", headers=C).json()) == 2   # lượt bị chặn không lưu
    monkeypatch.setattr(settings, "research_quota_per_hour", 0)                       # 0 = không giới hạn
    assert client.post("/api/v1/research", headers=C, json=body).status_code == 201
