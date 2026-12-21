"""
tests/test_scrum55_auth_review.py  –  ĐĂNG NHẬP, KHÔNG TỰ PHÊ DUYỆT, PHIÊN BẢN BÁO CÁO (SCRUM-55)
=================================================================================================
Tài khoản đăng nhập khai trong conftest.py (chuyenvien = researcher, thamdinh = reviewer, cùng tenant thtax).
Dùng model AI giả của test_ai_integration: không gọi AI thật, không tốn key của nhóm.
"""
import copy

from app.core import security
from app.core.config import settings
from app.core.database import SessionLocal
from app.models import AuditLog, User
from tests.helpers import auth, grant
from tests.test_ai_integration import ai_wired  # noqa: F401  (fixture)
from tests.test_scrum44_review import GOODS, _draft, _word

A, B, C, D = auth("alice", "thtax"), auth("bob", "other"), auth("carol", "thtax"), auth("dave", "thtax")


def _login(client, username, password):
    return client.post("/api/v1/auth/login", json={"username": username, "password": password})


def _bearer(r):
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


# ---------- Đăng nhập ----------

def test_dang_nhap_dung_nhan_token_dung_duoc_va_ghi_audit(client):
    r = _login(client, "chuyenvien", "matkhau-chuyenvien")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["token_type"] == "bearer" and body["expires_at"]
    assert body["user"] == {"user_id": "chuyenvien", "tenant_id": "thtax", "role": "researcher",
                            "roles": ["researcher"], "can_write": True, "can_review": False,
                            "is_admin": False}
    assert client.get("/api/v1/me", headers=_bearer(r)).json()["user_id"] == "chuyenvien"
    mid = client.post("/api/v1/matters", json={"title": "VAT", "client_name": "ABC"}, headers=_bearer(r)).json()["id"]
    assert client.get(f"/api/v1/matters/{mid}", headers=_bearer(r)).status_code == 200
    assert client.get(f"/api/v1/matters/{mid}", headers=B).status_code == 404
    with SessionLocal() as db:
        assert db.query(AuditLog).filter_by(action="auth.login", actor="chuyenvien").count() == 1


def test_sai_mat_khau_va_sai_ten_cung_mot_thong_bao(client):
    wrong_pw = _login(client, "chuyenvien", "matkhau-sai")
    unknown = _login(client, "khong-co-ai", "matkhau-chuyenvien")
    assert wrong_pw.status_code == unknown.status_code == 401
    assert wrong_pw.json() == unknown.json() == {"detail": "Sai tên đăng nhập hoặc mật khẩu"}
    assert _login(client, "", "x").status_code == 422
    with SessionLocal() as db:
        assert db.query(AuditLog).filter_by(action="auth.login").count() == 0


def test_token_bi_sua_het_han_doi_mat_khau_hoac_khoa_tai_khoan_deu_401(client, monkeypatch):
    token = _login(client, "thamdinh", "matkhau-thamdinh").json()["access_token"]
    me = lambda t: client.get("/api/v1/me", headers={"Authorization": f"Bearer {t}"}).status_code  # noqa: E731
    assert me(token) == 200
    payload, sig = token.split(".")
    other = _login(client, "chuyenvien", "matkhau-chuyenvien").json()["access_token"]
    assert me(f"{other.split('.')[0]}.{sig}") == 401        # đổi người trong token mà giữ chữ ký cũ
    assert me(f"{payload}.{sig[:-2]}xx") == 401              # sửa chữ ký
    assert me("khong.phai-token") == 401 and me("x" * 2000) == 401

    monkeypatch.setattr(settings, "auth_token_minutes", -1)  # token cấp ra đã hết hạn
    expired = _login(client, "thamdinh", "matkhau-thamdinh").json()["access_token"]
    assert me(expired) == 401
    monkeypatch.setattr(settings, "auth_token_minutes", 480)

    with SessionLocal() as db:                               # đổi mật khẩu -> token cũ hết hiệu lực
        db.get(User, "thamdinh").password_hash = security.hash_password("mat-khau-moi")
        db.commit()
    assert me(token) == 401
    fresh = _login(client, "thamdinh", "mat-khau-moi").json()["access_token"]
    assert me(fresh) == 200
    with SessionLocal() as db:                               # khóa tài khoản -> token đang dùng hết hiệu lực
        db.get(User, "thamdinh").is_active = False
        db.commit()
    assert me(fresh) == 401 and _login(client, "thamdinh", "mat-khau-moi").status_code == 401


def test_bam_mat_khau_khong_luu_mat_khau_goc():
    hashed = security.hash_password("mot-mat-khau")
    assert "mot-mat-khau" not in hashed and hashed.startswith("pbkdf2_sha256.")
    assert security._password_ok("mot-mat-khau", hashed) and not security._password_ok("sai", hashed)
    assert hashed != security.hash_password("mot-mat-khau")  # salt ngẫu nhiên


# ---------- Không tự phê duyệt ----------

def test_nguoi_tao_ban_nhap_khong_tu_phe_duyet(ai_wired):  # noqa: F811
    client = ai_wired
    mid = client.post("/api/v1/matters", json={"title": "VAT", "client_name": "ABC", "tax_period": "2026"},
                      headers=A).json()["id"]
    r = client.post("/api/v1/research", headers=A, json={
        "matter_id": mid, "question": "Mức thuế suất 10% áp dụng cho hàng hóa nào?", "tax_type": "VAT",
        "material_facts": "Bán máy tính trong nước", "case_facts": GOODS})
    assert r.json()["research_result"]["status"] == "draft", r.text
    hid = r.json()["history"]["id"]
    grant(mid, "thamdinh")
    assert client.post(f"/api/v1/matters/{mid}/history/{hid}/submit", headers=A).status_code == 200
    url = f"/api/v1/matters/{mid}/history/{hid}/review"
    r = client.post(url, headers=A, json={"decision": "approved"})
    assert r.status_code == 403 and "tự phê duyệt" in r.json()["detail"]
    # Người thẩm định đăng nhập bằng tài khoản khác thì duyệt được
    reviewer = _bearer(_login(client, "thamdinh", "matkhau-thamdinh"))
    r = client.post(url, headers=reviewer, json={"decision": "approved"})
    assert r.status_code == 200 and r.json()["reviewed_by"] == "thamdinh"


# ---------- Phiên bản báo cáo: sửa phải thẩm định lại ----------

def _sections(client, mid, hid):
    item = next(h for h in client.get(f"/api/v1/matters/{mid}/history", headers=A).json() if h["id"] == hid)
    return copy.deepcopy(item["research_result"]["sections"]), item["citations"][0]["source_id"]


def test_sua_ban_da_duyet_tao_phien_ban_moi_phai_duyet_lai(ai_wired):  # noqa: F811
    client = ai_wired
    mid, v1 = _draft(client)                                  # carol tra cứu
    assert client.post(f"/api/v1/matters/{mid}/history/{v1}/review", headers=A,
                       json={"decision": "approved"}).status_code == 200
    sections, sid = _sections(client, mid, v1)
    sections["analysis"] = [{"text": "Máy tính bán trong nước chịu thuế suất 10%, liên hệ 0912345678.",
                             "citation_ids": [sid]}]
    r = client.post(f"/api/v1/matters/{mid}/history/{v1}/revisions", headers=C,
                    json={"sections": sections, "note": "Bổ sung kết luận cụ thể"})
    assert r.status_code == 201, r.text
    v2 = r.json()
    assert v2["answer_version"] == 2 and v2["previous_version_id"] == v1 and v2["review_status"] == "draft"
    assert v2["actor"] == "carol" and v2["revision_note"] == "Bổ sung kết luận cụ thể" and v2["reviewed_by"] is None
    assert "0912345678" not in str(v2["research_result"]) and "0912345678" not in v2["answer"]
    assert [c["source_id"] for c in v2["citations"]] == [sid]

    old = next(h for h in client.get(f"/api/v1/matters/{mid}/history", headers=A).json() if h["id"] == v1)
    assert old["review_status"] == "superseded" and old["reviewed_by"] == "alice"  # nội dung + người duyệt cũ còn nguyên
    assert old["submitted_by"] == "carol" and old["submitted_at"]
    # Bản cũ không duyệt / sửa tiếp được nữa
    assert client.post(f"/api/v1/matters/{mid}/history/{v1}/review", headers=A,
                       json={"decision": "approved"}).status_code == 409
    assert client.post(f"/api/v1/matters/{mid}/history/{v1}/revisions", headers=C,
                       json={"sections": sections, "note": "x"}).status_code == 409

    text, _ = _word(client, mid, v1)
    assert "ĐÃ CÓ PHIÊN BẢN MỚI THAY THẾ" in text
    text, _ = _word(client, mid, v2["id"])
    assert "DỰ THẢO - CHƯA ĐƯỢC" in text and "Phiên bản: 2" in text and "Lý do sửa: Bổ sung kết luận" in text
    assert "Người sửa: carol" in text

    # Bản mới phải gửi thẩm định lại; đang chờ duyệt thì khóa sửa; người không viết / gửi phiên bản nào mới duyệt được
    v2url = f"/api/v1/matters/{mid}/history/{v2['id']}"
    assert client.post(f"{v2url}/review", headers=A, json={"decision": "approved"}).status_code == 409  # chưa gửi
    assert client.post(f"{v2url}/submit", headers=C).status_code == 200
    assert client.post(f"{v2url}/submit", headers=C).status_code == 409                                # gửi 2 lần
    assert client.post(f"{v2url}/revisions", headers=C, json={"sections": sections, "note": "x"}).status_code == 409
    r = client.post(f"/api/v1/matters/{mid}/history/{v2['id']}/review", headers=A, json={"decision": "approved"})
    assert r.status_code == 200, r.text
    text, _ = _word(client, mid, v2["id"])
    assert "ĐÃ ĐƯỢC CHUYÊN GIA PHÊ DUYỆT" in text
    with SessionLocal() as db:
        assert db.query(AuditLog).filter_by(action="history.revise", resource_id=v2["id"]).count() == 1


def test_ai_viet_mot_phien_ban_deu_khong_duoc_duyet_ban_do(ai_wired):  # noqa: F811
    client = ai_wired
    mid, v1 = _draft(client, submit=False)                    # carol viết v1
    sections, _ = _sections(client, mid, v1)
    v2 = client.post(f"/api/v1/matters/{mid}/history/{v1}/revisions", headers=A,
                     json={"sections": sections, "note": "alice sửa"}).json()["id"]
    assert client.post(f"/api/v1/matters/{mid}/history/{v2}/submit", headers=C).status_code == 200
    assert client.post(f"/api/v1/matters/{mid}/history/{v2}/review", headers=A,
                       json={"decision": "approved"}).status_code == 403   # alice sửa v2
    grant(mid, "chuyenvien")
    cv = _bearer(_login(client, "chuyenvien", "matkhau-chuyenvien"))
    reviewer = _bearer(_login(client, "thamdinh", "matkhau-thamdinh"))
    grant(mid, "thamdinh")
    assert client.post(f"/api/v1/matters/{mid}/history/{v2}/revisions", headers=reviewer,
                       json={"sections": sections, "note": "x"}).status_code == 403   # thẩm định không sửa (Q06)
    client.post(f"/api/v1/matters/{mid}/history/{v2}/review", headers=reviewer, json={"decision": "rejected", "note": "Sửa lại"})
    v3 = client.post(f"/api/v1/matters/{mid}/history/{v2}/revisions", headers=cv,
                     json={"sections": sections, "note": "chuyên viên khác sửa"}).json()
    assert v3["answer_version"] == 3
    assert client.post(f"/api/v1/matters/{mid}/history/{v3['id']}/submit", headers=cv).status_code == 200
    # alice chỉ viết v2 nhưng v3 dựa trên v2 -> vẫn không được duyệt v3
    assert client.post(f"/api/v1/matters/{mid}/history/{v3['id']}/review", headers=A,
                       json={"decision": "approved"}).status_code == 403


def test_nguoi_gui_tham_dinh_cung_khong_duoc_duyet(ai_wired):  # noqa: F811
    client = ai_wired
    mid, hid = _draft(client, submit=False)                   # carol viết, alice (chuyên viên + thẩm định) gửi
    base = f"/api/v1/matters/{mid}/history/{hid}"
    assert client.post(f"{base}/review", headers=A, json={"decision": "approved"}).status_code == 409  # chưa gửi
    grant(mid, "thamdinh")
    reviewer = _bearer(_login(client, "thamdinh", "matkhau-thamdinh"))
    assert client.post(f"{base}/submit", headers=reviewer).status_code == 403   # chỉ chuyên viên gửi (Q07)
    assert client.post(f"{base}/submit", headers=A).status_code == 200
    r = client.post(f"{base}/review", headers=A, json={"decision": "approved"})
    assert r.status_code == 403 and "gửi" in r.json()["detail"]
    assert client.post(f"{base}/review", headers=reviewer, json={"decision": "approved"}).status_code == 200
    with SessionLocal() as db:
        assert db.query(AuditLog).filter_by(action="history.submit", resource_id=hid).count() == 1


def test_dang_xuat_lam_token_cu_het_hieu_luc(client):
    tok = _bearer(_login(client, "chuyenvien", "matkhau-chuyenvien"))
    other = _bearer(_login(client, "chuyenvien", "matkhau-chuyenvien"))      # phiên ở máy khác
    assert client.post("/api/v1/auth/logout", headers=tok).status_code == 204
    assert client.get("/api/v1/me", headers=tok).status_code == 401
    assert client.get("/api/v1/me", headers=other).status_code == 401
    assert client.get("/api/v1/me", headers=_bearer(_login(client, "chuyenvien", "matkhau-chuyenvien"))).status_code == 200
    assert client.post("/api/v1/auth/logout").status_code == 401
    with SessionLocal() as db:
        assert db.query(AuditLog).filter_by(action="auth.logout", actor="chuyenvien").count() == 1


def test_ban_sua_sai_hoac_sai_quyen_bi_chan(ai_wired):  # noqa: F811
    client = ai_wired
    mid, v1 = _draft(client, submit=False)
    url = f"/api/v1/matters/{mid}/history/{v1}/revisions"
    sections, sid = _sections(client, mid, v1)

    fake = copy.deepcopy(sections)
    fake["authority"] = [{"text": "Nghị định bịa", "citation_ids": ["nguon-khong-co"]}]
    assert client.post(url, headers=C, json={"sections": fake, "note": "x"}).status_code == 422
    uncited = copy.deepcopy(sections)
    uncited["analysis"] = [{"text": "Kết luận không có căn cứ", "citation_ids": []}]
    assert client.post(url, headers=C, json={"sections": uncited, "note": "x"}).status_code == 422
    five = {k: v for k, v in sections.items() if k != "next_steps"}
    assert client.post(url, headers=C, json={"sections": five, "note": "x"}).status_code == 422
    assert client.post(url, headers=C, json={"sections": sections, "note": "  "}).status_code == 422
    assert client.post(url, headers=C, json={"sections": sections}).status_code == 422

    assert client.post(url, headers=D, json={"sections": sections, "note": "x"}).status_code == 403   # auditor
    assert client.post(url, headers=B, json={"sections": sections, "note": "x"}).status_code == 404   # tổ chức khác
    manual = client.post(f"/api/v1/matters/{mid}/history", json={"question": "lưu tay"}, headers=C).json()["id"]
    assert client.post(f"/api/v1/matters/{mid}/history/{manual}/revisions", headers=C,
                       json={"sections": sections, "note": "x"}).status_code == 409                 # không phải bản nháp
    assert client.delete(f"/api/v1/matters/{mid}", headers=C).status_code == 200
    assert client.post(url, headers=C, json={"sections": sections, "note": "x"}).status_code == 409   # hồ sơ lưu trữ
    # Không có bản nào bị đổi trạng thái vì các lần sửa hỏng
    items = client.get(f"/api/v1/matters/{mid}/history", headers=A).json()
    assert {h["review_status"] for h in items} == {"draft"} and len(items) == 2
    assert sid


def test_cau_hinh_tai_khoan_sai_thi_app_khong_khoi_dong():
    import pytest
    from app.core.config import Settings
    good = security.hash_password("mot-mat-khau")
    ok = Settings(auth_users=f"an:thtax:reviewer:{good}", auth_secret="k" * 32).auth_user_map
    assert ok["an"][:2] == ("thtax", "reviewer")
    for users, secret in ((f"an:thtax:sep:{good}", "k" * 32),            # vai trò lạ
                          ("an:thtax:reviewer:matkhau-goc", "k" * 32),    # quên băm mật khẩu
                          (f"an:thtax:reviewer:{good}", "ngan")):          # khóa ký quá ngắn
        with pytest.raises(ValueError):
            Settings(auth_users=users, auth_secret=secret).auth_user_map


# ---------- Tách hồ sơ giữa các chuyên viên (RFP SEC 01: matter isolation) ----------

def test_chuyen_vien_khong_thay_ho_so_cua_chuyen_vien_khac(client):
    h = _bearer(_login(client, "chuyenvien", "matkhau-chuyenvien"))
    mid = client.post("/api/v1/matters", json={"title": "Hồ sơ riêng", "client_name": "XYZ"}, headers=h).json()["id"]
    # carol cùng tổ chức, cùng vai trò chuyên viên: mọi đường vào hồ sơ đều 404
    for path in (f"/matters/{mid}", f"/matters/{mid}/history", f"/matters/{mid}/export"):
        assert client.get(f"/api/v1{path}", headers=C).status_code == 404, path
    assert client.patch(f"/api/v1/matters/{mid}", json={"title": "x"}, headers=C).status_code == 404
    r = client.post("/api/v1/research", json={"matter_id": mid, "question": "Thuế suất GTGT?"}, headers=C)
    assert r.status_code == 404
    assert mid not in [m["id"] for m in client.get("/api/v1/matters", headers=C).json()["items"]]
    # Thẩm định (alice) và kiểm toán (dave) chưa được phân công cũng không thấy; quản trị thấy để phân công
    for hdr in (A, D):
        assert client.get(f"/api/v1/matters/{mid}", headers=hdr).status_code == 404
    admin = _bearer(_login(client, "quantri", "matkhau-quantri"))
    assert client.get(f"/api/v1/matters/{mid}", headers=admin).status_code == 200
    # Quản trị cấp quyền -> thấy; thu hồi -> mất quyền ngay
    for uid, hdr in (("alice", A), ("dave", D)):
        grant(mid, uid)
        assert client.get(f"/api/v1/matters/{mid}", headers=hdr).status_code == 200
    assert mid in [m["id"] for m in client.get("/api/v1/matters", headers=A).json()["items"]]


# ---------- Hàng chờ thẩm định, rút lại bản đã gửi ----------

def test_hang_cho_tham_dinh_chi_hien_ban_duoc_giao_va_khong_phai_cua_minh(ai_wired):  # noqa: F811
    client = ai_wired
    queue = lambda h: client.get("/api/v1/reviews/pending", headers=h)  # noqa: E731
    mid, hid = _draft(client)                                 # carol soạn + gửi, alice được giao
    reviewer = _bearer(_login(client, "thamdinh", "matkhau-thamdinh"))
    r = queue(reviewer)
    assert r.status_code == 200 and r.json() == [] and r.headers["X-Total-Count"] == "0"   # chưa được giao
    r = queue(A)
    assert r.headers["X-Total-Count"] == "1"
    item = r.json()[0]
    assert item["id"] == hid and item["matter_title"] == "VAT máy tính" and item["client_name"] == "Công ty ABC"
    assert item["submitted_by"] == "carol" and item["answer_version"] == 1 and "research_result" not in item
    assert queue(C).status_code == 403 and queue(D).status_code == 403

    mid2, hid2 = _draft(client, submit=False)                 # bản nháp chưa gửi không vào hàng chờ
    assert queue(A).headers["X-Total-Count"] == "1"
    assert client.post(f"/api/v1/matters/{mid2}/history/{hid2}/submit", headers=A).status_code == 200
    assert [i["id"] for i in queue(A).json()] == [hid]       # alice tự gửi bản 2 -> không hiện cho alice
    grant(mid2, "thamdinh")
    assert [i["id"] for i in queue(reviewer).json()] == [hid2]
    assert client.delete(f"/api/v1/matters/{mid2}", headers=C).status_code == 200
    assert queue(reviewer).json() == []                       # hồ sơ đã lưu trữ không còn trong hàng chờ

    assert client.post(f"/api/v1/matters/{mid}/history/{hid}/review", headers=A,
                       json={"decision": "approved"}).status_code == 200
    assert queue(A).json() == []                              # duyệt xong thì ra khỏi hàng chờ


def test_rut_lai_ban_da_gui_ve_ban_nhap(ai_wired):  # noqa: F811
    client = ai_wired
    mid, hid = _draft(client)                                 # carol gửi
    base = f"/api/v1/matters/{mid}/history/{hid}"
    assert client.post(f"{base}/withdraw", headers=A).status_code == 403   # không phải người gửi
    assert client.post(f"{base}/withdraw", headers=D).status_code == 403   # kiểm toán không ghi
    r = client.post(f"{base}/withdraw", headers=C)
    assert r.status_code == 200, r.text
    assert r.json()["review_status"] == "draft" and r.json()["submitted_by"] is None
    assert client.post(f"{base}/withdraw", headers=C).status_code == 409   # không còn chờ
    assert client.post(f"{base}/review", headers=A, json={"decision": "approved"}).status_code == 409  # chưa gửi lại
    assert client.get("/api/v1/reviews/pending", headers=A).json() == []
    n = len(client.get(f"/api/v1/matters/{mid}/history", headers=C).json())
    assert client.post(f"{base}/submit", headers=C).status_code == 200    # KT18: gửi lại nguyên V1
    assert len(client.get(f"/api/v1/matters/{mid}/history", headers=C).json()) == n  # không đẻ bản sao
    assert client.post(f"{base}/withdraw", headers=C).status_code == 200  # thu hồi lần nữa

    sections, _ = _sections(client, mid, hid)                 # rút về rồi thì sửa được
    v2 = client.post(f"{base}/revisions", headers=C, json={"sections": sections, "note": "Sửa lỗi chính tả"})
    assert v2.status_code == 201, v2.text
    v2url = f"/api/v1/matters/{mid}/history/{v2.json()['id']}"
    assert client.post(f"{v2url}/submit", headers=C).status_code == 200
    assert client.post(f"{base}/review", headers=A, json={"decision": "approved"}).status_code == 409  # KT19: V1 đã bị V2 thay
    assert client.post(f"{v2url}/review", headers=A, json={"decision": "approved"}).status_code == 200
    assert client.post(f"{v2url}/withdraw", headers=C).status_code == 409  # đã duyệt thì không rút được
    with SessionLocal() as db:
        assert db.query(AuditLog).filter_by(action="history.withdraw", resource_id=hid).count() == 2
