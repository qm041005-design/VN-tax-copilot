"""
tests/test_scrum55_admin.py  –  QUẢN TRỊ TÀI KHOẢN, CẤP QUYỀN HỒ SƠ, NHẬT KÝ (SCRUM-55, RFP SEC 01 / SEC 04)
============================================================================================================
quantri = admin (không có reviewer), thamdinh = reviewer, chuyenvien = researcher: tài khoản đăng nhập trong conftest.
carol (researcher), dave (auditor), bob (tổ chức khác): token cố định. Không gọi AI thật.
"""
from app.core.database import SessionLocal
from app.models import AuditLog, User
from tests.helpers import auth, grant
from tests.test_ai_integration import ai_wired  # noqa: F401  (fixture)
from tests.test_scrum44_review import _draft

B, C, D = auth("bob", "thtax-khac"), auth("carol", "thtax"), auth("dave", "thtax")


def _login(client, user, password):
    r = client.post("/api/v1/auth/login", json={"username": user, "password": password})
    return {"Authorization": f"Bearer {r.json()['access_token']}"} if r.status_code == 200 else r.status_code


def _admin(client):
    return _login(client, "quantri", "matkhau-quantri")


def test_chi_quan_tri_quan_ly_tai_khoan(client):
    for hdr in (C, D, _login(client, "thamdinh", "matkhau-thamdinh")):
        assert client.get("/api/v1/admin/users", headers=hdr).status_code == 403
        assert client.post("/api/v1/admin/users", headers=hdr, json={
            "user_id": "hacker", "roles": ["admin"], "password": "12345678"}).status_code == 403
    users = client.get("/api/v1/admin/users", headers=_admin(client)).json()
    assert {u["user_id"] for u in users} == {"chuyenvien", "thamdinh", "quantri"}
    assert all("password" not in str(u) for u in users)


def test_tao_tai_khoan_doi_vai_tro_khoa_mo_dat_lai_mat_khau(client):
    adm = _admin(client)
    r = client.post("/api/v1/admin/users", headers=adm, json={
        "user_id": "nguyenvana", "display_name": "Nguyễn Văn A", "roles": ["researcher"], "password": "tam-thoi-123"})
    assert r.status_code == 201, r.text
    assert r.json()["roles"] == ["researcher"] and r.json()["is_active"] and r.json()["tenant_id"] == "thtax"
    assert client.post("/api/v1/admin/users", headers=adm, json={
        "user_id": "nguyenvana", "roles": ["researcher"], "password": "tam-thoi-123"}).status_code == 409
    for bad in ({"roles": ["sep"]}, {"roles": []}, {"user_id": "A B"}, {"password": "ngan"}):
        body = {"user_id": "nguyenvanb", "roles": ["researcher"], "password": "tam-thoi-123", **bad}
        assert client.post("/api/v1/admin/users", headers=adm, json=body).status_code == 422, bad

    me = lambda h: client.get("/api/v1/me", headers=h)  # noqa: E731
    a = _login(client, "nguyenvana", "tam-thoi-123")
    assert me(a).json()["roles"] == ["researcher"] and not me(a).json()["can_review"]
    # Đổi vai trò: có hiệu lực ngay với token đang dùng
    r = client.patch("/api/v1/admin/users/nguyenvana", headers=adm, json={"roles": ["reviewer", "researcher"]})
    assert r.status_code == 200 and r.json()["roles"] == ["researcher", "reviewer"]
    assert me(a).json()["can_review"]
    # Khóa: token đang dùng và đăng nhập mới đều 401; mở khóa đăng nhập lại được
    assert client.patch("/api/v1/admin/users/nguyenvana", headers=adm, json={"is_active": False}).status_code == 200
    assert me(a).status_code == 401 and _login(client, "nguyenvana", "tam-thoi-123") == 401
    client.patch("/api/v1/admin/users/nguyenvana", headers=adm, json={"is_active": True})
    a = _login(client, "nguyenvana", "tam-thoi-123")
    # Đặt lại mật khẩu: token cũ hết hiệu lực
    client.patch("/api/v1/admin/users/nguyenvana", headers=adm, json={"password": "mat-khau-moi-1"})
    assert me(a).status_code == 401 and isinstance(_login(client, "nguyenvana", "mat-khau-moi-1"), dict)

    with SessionLocal() as db:
        logs = db.query(AuditLog).filter(AuditLog.resource_id == "nguyenvana").all()
        acts = [(l.action, l.detail) for l in logs]
    assert any(a == "user.create" for a, _ in acts)
    assert any(d.get("roles") == {"before": ["researcher"], "after": ["researcher", "reviewer"]} for _, d in acts)
    assert any(d.get("is_active") is False for _, d in acts) and any(d.get("password_reset") for _, d in acts)
    assert "mat-khau-moi-1" not in str(acts) and "tam-thoi-123" not in str(acts)


def test_quan_tri_khong_tu_khoa_minh_va_khong_sua_to_chuc_khac(client):
    adm = _admin(client)
    assert client.patch("/api/v1/admin/users/quantri", headers=adm, json={"is_active": False}).status_code == 409
    assert client.patch("/api/v1/admin/users/quantri", headers=adm, json={"roles": ["reviewer"]}).status_code == 409
    # không tự nâng quyền (KT10); gửi lại đúng vai trò cũ thì không sao
    assert client.patch("/api/v1/admin/users/quantri", headers=adm, json={"roles": ["admin", "reviewer"]}).status_code == 409
    assert client.patch("/api/v1/admin/users/quantri", headers=adm, json={"roles": ["admin"]}).status_code == 200
    with SessionLocal() as db:
        db.add(User(user_id="nguoingoai", tenant_id="cong-ty-khac", roles="admin", password_hash="x"))
        db.commit()
    assert client.patch("/api/v1/admin/users/nguoingoai", headers=adm, json={"is_active": False}).status_code == 404
    assert "nguoingoai" not in {u["user_id"] for u in client.get("/api/v1/admin/users", headers=adm).json()}


def test_quan_tri_khong_duyet_neu_thieu_vai_tro_reviewer(ai_wired):  # noqa: F811
    client = ai_wired
    mid, hid = _draft(client)
    adm = _admin(client)
    url = f"/api/v1/matters/{mid}/history/{hid}/review"
    word = f"/api/v1/matters/{mid}/history/{hid}/export"
    # Quản trị thấy thông tin hồ sơ để phân công, nhưng không đọc / xuất / duyệt nội dung (bảng phân quyền Q03, Q11, KT10)
    assert client.get(f"/api/v1/matters/{mid}", headers=adm).status_code == 200
    assert client.get(f"/api/v1/matters/{mid}/history", headers=adm).status_code == 404
    assert client.get(word, headers=adm).status_code == 404
    assert client.post(url, headers=adm, json={"decision": "approved"}).status_code == 403   # thiếu reviewer
    base = f"/api/v1/admin/matters/{mid}/access"
    assert client.put(f"{base}/quantri", headers=adm).status_code == 409        # không tự cấp quyền cho mình
    client.post("/api/v1/admin/users", headers=adm, json={"user_id": "quantri2", "display_name": "QT2",
                                                         "roles": ["admin"], "password": "mat-khau-qt2"})
    adm2 = _login(client, "quantri2", "mat-khau-qt2")
    # quản trị khác cấp quyền đọc + xuất cho quản trị (KT17, KT21): đọc, xuất được nhưng vẫn không duyệt được
    assert client.put(f"{base}/quantri", headers=adm2).status_code == 200
    assert client.get(f"/api/v1/matters/{mid}/history", headers=adm).status_code == 200
    assert client.get(word, headers=adm).status_code == 403                    # chưa được cấp quyền xuất
    assert client.put(f"{base}/quantri", headers=adm2, json={"can_export": True}).status_code == 200
    assert client.get(word, headers=adm).status_code == 200
    assert client.post(url, headers=adm, json={"decision": "approved"}).status_code == 403   # vẫn thiếu reviewer
    # cấp thêm vai trò thẩm định -> duyệt được như một người thẩm định
    assert client.patch("/api/v1/admin/users/quantri", headers=adm2, json={"roles": ["admin", "reviewer"]}).status_code == 200
    assert client.post(url, headers=adm, json={"decision": "approved"}).status_code == 200


def test_cap_va_thu_hoi_quyen_ho_so(ai_wired):  # noqa: F811
    client = ai_wired
    mid, hid = _draft(client)                       # hồ sơ của carol
    adm, cv = _admin(client), _login(client, "chuyenvien", "matkhau-chuyenvien")
    base = f"/api/v1/admin/matters/{mid}/access"
    assert client.get(f"/api/v1/matters/{mid}", headers=cv).status_code == 404
    assert client.put(f"{base}/chuyenvien", headers=cv).status_code == 403          # không phải quản trị
    r = client.put(f"{base}/chuyenvien", headers=adm)
    assert r.status_code == 200 and r.json()["granted_by"] == "quantri"
    assert client.put(f"{base}/chuyenvien", headers=adm).status_code == 200          # cấp lại không lỗi
    assert client.get(f"/api/v1/matters/{mid}", headers=cv).status_code == 200
    assert {a["user_id"] for a in client.get(base, headers=adm).json()} >= {"chuyenvien"}
    assert client.put(f"{base}/khong-co-ai", headers=adm).status_code == 404
    assert client.delete(f"{base}/chuyenvien", headers=adm).status_code == 204
    assert client.get(f"/api/v1/matters/{mid}", headers=cv).status_code == 404
    assert client.delete(f"{base}/chuyenvien", headers=adm).status_code == 404
    with SessionLocal() as db:
        acts = [l.action for l in db.query(AuditLog).filter_by(resource_id=mid).all()]
    assert acts.count("access.grant") == 1 and acts.count("access.revoke") == 1


def test_quyen_xuat_bao_cao_va_json_cap_rieng_theo_ho_so(ai_wired):  # noqa: F811
    """Bảng phân quyền v1.1 Q11, Q11b, Q15; KT13, KT22, KT23, KT24."""
    client = ai_wired
    mid, hid = _draft(client)                       # hồ sơ của carol, bản đang chờ duyệt
    adm, cv = _admin(client), _login(client, "chuyenvien", "matkhau-chuyenvien")
    base, word, js = (f"/api/v1/admin/matters/{mid}/access/chuyenvien",
                      f"/api/v1/matters/{mid}/history/{hid}/export", f"/api/v1/matters/{mid}/export")

    def put(**flags):
        r = client.put(base, headers=adm, json=flags or None)
        assert r.status_code == 200, r.text
        return r.json()["can_export"], r.json()["can_export_json"]

    assert client.get(word, headers=cv).status_code == 404                     # thiếu quyền đọc
    assert put() == (False, False)
    assert client.get(word, headers=cv).status_code == 403                     # đọc được, thiếu quyền xuất
    assert client.get(js, headers=cv).status_code == 403
    assert put(can_export=True) == (True, False)
    r = client.get(word, headers=cv)                                            # đủ quyền, bản chờ duyệt -> DỰ THẢO
    assert r.status_code == 200 and b"word/document.xml" in r.content
    assert client.get(js, headers=cv).status_code == 403                       # quyền báo cáo không gồm JSON
    assert put(can_export_json=True) == (True, True)
    assert client.get(js, headers=cv).status_code == 200
    assert put(can_export_json=False) == (True, False)                         # thu hồi JSON, giữ quyền báo cáo
    assert client.get(js, headers=cv).status_code == 403 and client.get(word, headers=cv).status_code == 200
    assert put(can_export=False) == (False, False)                             # thu hồi xuất, vẫn đọc được
    assert client.get(word, headers=cv).status_code == 403
    assert client.get(f"/api/v1/matters/{mid}/history", headers=cv).status_code == 200
    put(can_export=False)                                                       # không đổi gì -> không ghi log
    with SessionLocal() as db:
        logs = [{k: v for k, v in l.detail.items() if k != "request_id"}
                for l in db.query(AuditLog).filter_by(action="access.grant", resource_id=mid).all()
                if l.detail.get("user_id") == "chuyenvien"]
        status = db.query(AuditLog).filter_by(action="history.review").count()
    assert len(logs) == 5 and logs[0] == {"user_id": "chuyenvien", "can_export": False, "can_export_json": False}
    assert {"user_id": "chuyenvien", "can_export": {"before": True, "after": False}} in logs   # Q14: trước và sau
    assert status == 0                                                          # xuất không đổi trạng thái duyệt


def test_nhat_ky_cho_quan_tri_va_kiem_toan(ai_wired):  # noqa: F811
    client = ai_wired
    mid, hid = _draft(client)
    client.get(f"/api/v1/matters/{mid}/history/{hid}/export", headers=C)        # xuất Word -> có log
    client.post("/api/v1/auth/login", json={"username": "chuyenvien", "password": "sai-mat-khau"})
    adm = _admin(client)
    assert client.get("/api/v1/audit", headers=C).status_code == 403             # chuyên viên
    assert client.get("/api/v1/audit", headers=D).status_code == 403             # kiểm toán phải chọn hồ sơ
    assert client.get(f"/api/v1/audit?matter_id={mid}", headers=D).status_code == 404  # chưa được cấp quyền
    grant(mid, "dave")  # dave dùng token cố định (không có trong bảng users) nên cấp thẳng vào DB
    r = client.get(f"/api/v1/audit?matter_id={mid}", headers=D)
    assert r.status_code == 200, r.text
    acts = {l["action"] for l in r.json()}
    assert {"matter.create", "history.create", "history.export_docx"} <= acts and "user.create" not in acts
    r = client.get("/api/v1/audit?limit=200", headers=adm)
    acts = {l["action"] for l in r.json()}
    # quản trị chỉ xem nhật ký quản trị, không xem nhật ký nghiệp vụ (Q16)
    assert {"auth.login", "auth.login_failed"} <= acts and not any(a.startswith(("history.", "matter.")) for a in acts)
    only = client.get("/api/v1/audit?action=auth.login_failed", headers=adm).json()
    assert only and {l["actor"] for l in only} == {"chuyenvien"}
    assert client.get("/api/v1/audit", headers=B).status_code == 403


def test_thieu_auth_secret_thi_khong_dang_nhap_duoc(client, monkeypatch):
    from app.core.config import settings
    adm = _admin(client)
    monkeypatch.setattr(settings, "auth_secret", "")
    r = client.post("/api/v1/auth/login", json={"username": "quantri", "password": "matkhau-quantri"})
    assert r.status_code == 503
    assert client.get("/api/v1/me", headers=adm).status_code == 401   # token đã cấp cũng bị từ chối


def test_gui_roles_null_khong_tinh_la_bo_quyen_quan_tri(client):
    adm = _admin(client)
    r = client.patch("/api/v1/admin/users/quantri", headers=adm, json={"roles": None, "display_name": "Quản trị"})
    assert r.status_code == 200 and r.json()["roles"] == ["admin"] and r.json()["display_name"] == "Quản trị"


# ---------- SEC 04: log xem hồ sơ, nguồn truy hồi, nhật ký chống sửa ----------

def test_log_xem_ho_so_va_nguon_truy_hoi(ai_wired):  # noqa: F811
    client = ai_wired
    mid, hid = _draft(client)
    client.get(f"/api/v1/matters/{mid}", headers=C)
    client.get(f"/api/v1/matters/{mid}/history", headers=C)
    with SessionLocal() as db:
        acts = {(l.action, l.actor) for l in db.query(AuditLog).filter_by(resource_id=mid).all()}
        created = db.query(AuditLog).filter_by(action="history.create", resource_id=hid).one()
    assert {("matter.view", "carol"), ("history.view", "carol")} <= acts
    assert created.detail["source_ids"] and all(created.detail["source_ids"])


def test_nhat_ky_chong_sua_va_xoa(ai_wired):  # noqa: F811
    client = ai_wired
    _draft(client)
    adm = _admin(client)
    assert client.get("/api/v1/audit/verify", headers=C).status_code == 403
    r = client.get("/api/v1/audit/verify", headers=adm).json()
    assert r["ok"] and r["checked"] >= 4, r
    assert client.get("/api/v1/audit/verify", headers=D).json()["ok"]          # kiểm toán cũng kiểm được
    with SessionLocal() as db:
        rows = db.query(AuditLog).filter_by(tenant_id="thtax").order_by(AuditLog.created_at, AuditLog.id).all()
        assert all(r.hash for r in rows) and rows[1].prev_hash == rows[0].hash
        victim, middle = rows[1].id, rows[2].id
        db.query(AuditLog).filter_by(id=victim).update({"actor": "nguoi-khac"})   # sửa thẳng trong DB
        db.commit()
    r = client.get("/api/v1/audit/verify", headers=adm).json()
    assert not r["ok"] and r["broken_at"] == str(victim) and "sửa" in r["reason"]
    with SessionLocal() as db:
        db.query(AuditLog).filter_by(id=victim).delete()                          # xóa dòng giữa chuỗi
        db.commit()
    r = client.get("/api/v1/audit/verify", headers=adm).json()
    assert not r["ok"] and r["broken_at"] == str(middle)
