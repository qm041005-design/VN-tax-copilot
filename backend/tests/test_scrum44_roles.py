"""
tests/test_scrum44_roles.py  –  VAI TRÒ (SEC 01), CHẶN KẾT QUẢ GIẢ, XUẤT JSON (DAT 04), MÃ REQUEST (ARC 04)
==========================================================================================================
alice = reviewer, carol = researcher (cùng tenant thtax), dave = auditor (chỉ xem), bob = tenant khác.
"""
import json
import uuid

import pytest

from app.core.config import Settings
from app.core.database import SessionLocal
from app.models import AuditLog, MatterAccess
from tests.helpers import auth, grant
from tests.test_ai_integration import ai_wired  # noqa: F401  (fixture)
from tests.test_scrum44_review import _draft

A, B, C, D = auth("alice", "thtax"), auth("bob", "other"), auth("carol", "thtax"), auth("dave", "thtax")


def test_doc_vai_tro_trong_auth_tokens():
    tokens = Settings(auth_tokens="tok-1234567890abcd:u1:t1,tok-abcdefghijklmn:u2:t1:auditor").auth_token_map
    assert tokens["tok-1234567890abcd"] == ("u1", "t1", "researcher")   # thiếu vai trò -> researcher
    assert tokens["tok-abcdefghijklmn"] == ("u2", "t1", "auditor")
    with pytest.raises(ValueError):
        Settings(auth_tokens="tok-1234567890abcd:u1:t1:boss").auth_token_map  # vai trò lạ -> không khởi động


def test_me_tra_vai_tro(client):
    assert client.get("/api/v1/me").status_code == 401
    assert client.get("/api/v1/me", headers=A).json() == {
        "user_id": "alice", "tenant_id": "thtax", "role": "researcher", "roles": ["researcher", "reviewer"],
        "can_write": True, "can_review": True, "is_admin": False}
    me = client.get("/api/v1/me", headers=D).json()
    assert me["role"] == "auditor" and not me["can_write"] and not me["can_review"]


def test_chi_reviewer_duoc_phe_duyet_auditor_chi_xem(ai_wired):  # noqa: F811
    client = ai_wired
    mid, hid = _draft(client)
    grant(mid, "dave")  # kiểm toán chỉ xem được hồ sơ được cấp quyền
    url = f"/api/v1/matters/{mid}/history/{hid}/review"
    assert client.post(url, headers=C, json={"decision": "approved"}).status_code == 403   # researcher
    assert client.post(url, headers=D, json={"decision": "approved"}).status_code == 403   # auditor
    assert client.post(url, headers=B, json={"decision": "approved"}).status_code == 403   # không phải reviewer

    # auditor xem được hồ sơ, lịch sử; không xuất, không tạo / sửa / tra cứu / lưu trữ được (bảng phân quyền Q11)
    assert client.get(f"/api/v1/matters/{mid}/history", headers=D).status_code == 200
    assert client.get(f"/api/v1/matters/{mid}/history/{hid}/export", headers=D).status_code == 403
    assert client.post("/api/v1/matters", headers=D, json={"title": "x", "client_name": "y"}).status_code == 403
    assert client.patch(f"/api/v1/matters/{mid}", headers=D, json={"title": "z"}).status_code == 403
    assert client.delete(f"/api/v1/matters/{mid}", headers=D).status_code == 403
    assert client.post("/api/v1/research", headers=D, json={"matter_id": mid, "question": "Thuế suất?"}).status_code == 403

    assert client.post(url, headers=A, json={"decision": "approved"}).status_code == 200      # reviewer


def test_luu_lich_su_thu_cong_khong_nhan_ket_qua_gia(client):
    mid = client.post("/api/v1/matters", headers=C, json={"title": "Giả", "client_name": "X"}).json()["id"]
    fake = {"status": "draft", "sections": {}, "citations": []}
    r = client.post(f"/api/v1/matters/{mid}/history", headers=C, json={"question": "Q", "research_result": fake})
    assert r.status_code == 422
    assert client.post(f"/api/v1/matters/{mid}/history", headers=C, json={"question": "Q"}).status_code == 201


def test_xuat_json_ho_so_co_audit_va_chan_tenant_khac(ai_wired):  # noqa: F811
    client = ai_wired
    mid, hid = _draft(client)
    url = f"/api/v1/matters/{mid}/export"
    assert client.get(url, headers=A).status_code == 403  # quyền xuất báo cáo không bao gồm JSON (Q11b)
    with SessionLocal() as db:
        db.get(MatterAccess, (uuid.UUID(mid), "alice")).can_export_json = True
        db.commit()
    assert client.get(url, headers=A).status_code == 200  # cấp riêng quyền JSON
    grant(mid, "dave")
    assert client.get(url, headers=D).status_code == 403  # kiểm toán mới có quyền đọc, chưa có quyền xuất
    assert client.get(f"/api/v1/matters/{mid}/export", headers=B).status_code == 404  # tổ chức khác
    r = client.get(f"/api/v1/matters/{mid}/export", headers=C)
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/json")
    body = json.loads(r.content)
    assert body["matter"]["id"] == mid and body["history_total"] == 1 and not body["history_truncated"]
    assert body["history"][0]["id"] == hid and body["history"][0]["research_result"]["status"] == "draft"
    assert body["exported_by"] == "carol"
    with SessionLocal() as db:
        assert db.query(AuditLog).filter_by(action="matter.export_json", resource_id=mid).count() == 2


@pytest.mark.parametrize("flag,on", [("true", True), ("TRUE", True), ("false", False), ("", False)])
def test_tat_ai_thi_health_va_lich_su_khong_bao_co_model(client, monkeypatch, flag, on):
    """RESEARCH_AI_ENABLED khác true thì provider không gọi model -> không được ghi là model đã trả lời."""
    s = Settings(_env_file=None, research_ai_enabled=flag, research_assessor="a:b", research_completion="c:d",
                 research_ai_model="gpt-x")
    assert s.ai_enabled is on and s.research_ai_model == ("gpt-x" if on else "")
    monkeypatch.setattr("app.main.settings", s)
    assert client.get("/health").json()["ai_enabled"] is on


def test_ma_request_va_trang_thai_ai(ai_wired):  # noqa: F811
    client = ai_wired
    r = client.get("/health", headers={"X-Request-ID": "abc12345-req"})
    assert r.headers["X-Request-ID"] == "abc12345-req" and "ai_enabled" in r.json()
    bad = client.get("/health", headers={"X-Request-ID": "x\r\ninjected"}).headers["X-Request-ID"]
    assert bad != "x\r\ninjected" and len(bad) == 32                # mã lạ -> tự sinh mã mới

    mid = client.post("/api/v1/matters", headers=A, json={"title": "Req", "client_name": "X"}).json()["id"]
    r = client.post("/api/v1/research", headers={**A, "X-Request-ID": "trace-0001"},
                    json={"matter_id": mid, "question": "Thuế suất GTGT máy tính?"})
    assert r.status_code == 201
    hid = r.json()["history"]["id"]
    with SessionLocal() as db:
        row = db.query(AuditLog).filter_by(action="research.guardrail", resource_id=hid).one()
        assert row.detail["request_id"] == "trace-0001"


def test_ky_thue_ho_so_sai_dinh_dang_bi_chan_va_luu_tay_van_che_du_lieu_ca_nhan(client):
    """UAT 12/12: kỳ thuế bậy làm hỏng mọi lượt tra cứu; lưu lịch sử tay không được bỏ qua bước che CCCD/SĐT."""
    for bad in ("nam ngoai", "2026-13", "Q1/2026"):
        assert client.post("/api/v1/matters", json={"title": "t", "client_name": "c", "tax_period": bad}, headers=A).status_code == 422
    mid = client.post("/api/v1/matters", json={"title": "t", "client_name": "c", "tax_period": " 2026-Q1 "}, headers=A).json()["id"]
    assert client.get(f"/api/v1/matters/{mid}", headers=A).json()["tax_period"] == "2026-Q1"
    assert client.patch(f"/api/v1/matters/{mid}", json={"tax_period": "abc"}, headers=A).status_code == 422
    h = client.post(f"/api/v1/matters/{mid}/history", headers=A, json={
        "question": "Ông A CCCD 001203004567 SĐT 0912345678 hỏi thuế", "material_facts": "email a@congty.vn",
        "case_facts": {"goods_description": "gọi 0912345678"}, "answer": "liên hệ 0912345678"}).json()
    saved = str(h)
    assert "001203004567" not in saved and "0912345678" not in saved and "a@congty.vn" not in saved
