"""
tests/test_rfp_retention.py  –  GIỮ / XÓA HẲN HỒ SƠ (RFP DAT 05)
"""
import uuid
from datetime import timedelta

from app.core.database import SessionLocal
from app.models import Annotation, AuditLog, Matter, MatterAccess, MatterDocument, ResearchHistory, SavedSearch
from app.models.base_mixins import utcnow
from scripts import apply_retention
from tests.helpers import auth, grant
from tests.test_scrum55_admin import _admin
from tests.test_scrum72_documents import docx, upload

C = auth("carol", "thtax")


def _full_matter(client):
    mid = client.post("/api/v1/matters", headers=C, json={"title": "Xóa", "client_name": "Khách cũ"}).json()["id"]
    hid = client.post(f"/api/v1/matters/{mid}/history", headers=C, json={"question": "Q"}).json()["id"]
    client.post(f"/api/v1/matters/{mid}/history/{hid}/notes", headers=C, json={"text": "ghi chú"})
    client.post(f"/api/v1/matters/{mid}/saved-searches", headers=C, json={"name": "s", "query": {"question": "q"}})
    assert upload(client, mid, "hop-dong.docx", docx("Hợp đồng")).status_code == 201
    grant(mid, "dave")
    return mid


def _left(mid):
    m = uuid.UUID(mid)
    with SessionLocal() as db:
        return [db.query(t).filter_by(matter_id=m).count() for t in (ResearchHistory, Annotation, SavedSearch, MatterAccess, MatterDocument)]


def test_xoa_han_chi_ho_so_da_luu_tru_va_khong_bi_giu(client):
    adm, mid = _admin(client), _full_matter(client)
    url = f"/api/v1/admin/matters/{mid}"
    assert client.delete(url, headers=C).status_code == 403                       # chỉ quản trị
    assert client.delete(url, headers=adm).status_code == 409                     # chưa lưu trữ
    assert client.delete(f"/api/v1/matters/{mid}", headers=C).status_code == 200  # chuyên viên lưu trữ
    assert client.put(f"{url}/legal-hold", headers=adm, json={"hold": True}).json()["legal_hold"] is True
    assert client.delete(url, headers=adm).status_code == 409                     # đang giữ theo yêu cầu pháp lý
    client.put(f"{url}/legal-hold", headers=adm, json={"hold": False})
    r = client.delete(url, headers=adm)
    assert r.status_code == 200 and r.json()["deleted"] == {"annotations": 1, "saved_searches": 1, "documents": 1, "access": 1, "history": 1}
    assert _left(mid) == [0] * 5 and client.get(f"/api/v1/matters/{mid}", headers=C).status_code == 404
    with SessionLocal() as db:
        assert db.get(Matter, uuid.UUID(mid)) is None
        acts = [l.action for l in db.query(AuditLog).filter_by(resource_id=mid).all()]
    assert "matter.create" in acts and acts.count("matter.legal_hold") == 2 and acts[-1] == "matter.purge"  # nhật ký giữ lại
    assert client.get("/api/v1/audit/verify", headers=adm).json()["ok"] is True
    assert "matter.purge" in {l["action"] for l in client.get("/api/v1/audit?limit=200", headers=adm).json()}


def test_script_xoa_ho_so_qua_han_bo_qua_ho_so_bi_giu(client):
    old, held, recent = (_full_matter(client) for _ in range(3))
    for mid in (old, held, recent):
        client.delete(f"/api/v1/matters/{mid}", headers=C)
    with SessionLocal() as db:
        for mid in (old, held):
            db.get(Matter, uuid.UUID(mid)).updated_at = utcnow() - timedelta(days=800)
        db.get(Matter, uuid.UUID(held)).legal_hold = True
        db.commit()
    assert apply_retention.main([]) == 1 and _left(old) != [0] * 5          # chạy thử: không xóa
    assert apply_retention.main(["--apply"]) == 1
    assert _left(old) == [0] * 5 and _left(held)[0] == 1 and _left(recent)[0] == 1
