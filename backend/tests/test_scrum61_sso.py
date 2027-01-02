"""
tests/test_scrum61_sso.py  –  ĐĂNG NHẬP SSO + MFA QUA KEYCLOAK (RFP SEC 01, SCRUM-61, KT01)
=========================================================================================
Không cần Keycloak thật: test tự sinh khóa RSA, ký token RS256 giống Keycloak, và thay hàm tải JWKS.
"""
import base64
import hashlib
import json
import random
import time

import pytest

from app.core import oidc
from app.core.config import settings
from app.core.database import SessionLocal
from app.models import User

ISSUER = "http://localhost:8080/realms/thtax"


def _prime(bits, rnd):
    while True:
        p = rnd.getrandbits(bits) | (1 << (bits - 1)) | 1
        d, s = p - 1, 0
        while d % 2 == 0:
            d, s = d // 2, s + 1
        for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
            x = pow(a, d, p)
            if x in (1, p - 1):
                continue
            for _ in range(s - 1):
                x = pow(x, 2, p)
                if x == p - 1:
                    break
            else:
                break
        else:
            return p


def _rsa(seed):
    rnd, e = random.Random(seed), 65537
    while True:
        p, q = _prime(512, rnd), _prime(512, rnd)
        phi = (p - 1) * (q - 1)
        if p != q and phi % e:
            return p * q, e, pow(e, -1, phi)


N, E, D_ = _rsa(61)
N2, E2, D2 = _rsa(62)  # khóa của kẻ giả mạo


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _token(claims=None, kid="k1", alg="RS256", key=(N, D_), **over):
    now = int(time.time())
    body = {"iss": ISSUER, "aud": ["vntax-backend", "account"], "exp": now + 300, "iat": now,
            "preferred_username": "demo-researcher", "realm_access": {"roles": ["admin"]}} | (claims or {})
    body = {k: v for k, v in (body | over).items() if v is not None}
    signed = f"{_b64(json.dumps({'alg': alg, 'kid': kid}).encode())}.{_b64(json.dumps(body).encode())}"
    n, d = key
    size = (n.bit_length() + 7) // 8
    em = b"\x00\x01" + b"\xff" * (size - 54) + b"\x00" + oidc._SHA256_DIGEST_INFO + hashlib.sha256(signed.encode()).digest()
    return f"{signed}.{_b64(pow(int.from_bytes(em, 'big'), d, n).to_bytes(size, 'big'))}"


def _h(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sso(client, monkeypatch):
    calls = []

    def fetch():
        calls.append(1)
        return {"k1": (N, E)}

    monkeypatch.setattr(settings, "oidc_issuer", ISSUER)
    monkeypatch.setattr(oidc, "_fetch_jwks", fetch)
    monkeypatch.setattr(oidc, "_keys", {})
    monkeypatch.setattr(oidc, "_fetched_at", 0.0)
    with SessionLocal() as db:
        db.add(User(user_id="demo-researcher", tenant_id="thtax", roles="researcher", password_hash="sso-only"))
        db.commit()
    client.calls = calls
    return client


def test_token_keycloak_hop_le_dung_vai_tro_trong_db(sso):
    r = sso.get("/api/v1/me", headers=_h(_token()))
    assert r.status_code == 200, r.text
    # vai trò lấy từ DB của ứng dụng, không tin vai trò "admin" ghi trong token
    assert r.json()["roles"] == ["researcher"] and not r.json()["is_admin"]
    assert sso.post("/api/v1/matters", headers=_h(_token()), json={"title": "SSO", "client_name": "X"}).status_code == 201
    sso.get("/api/v1/me", headers=_h(_token()))
    assert len(sso.calls) == 1  # JWKS tải 1 lần rồi dùng lại


@pytest.mark.parametrize("bad", [
    {"iss": "http://keycloak-gia/realms/thtax"},            # sai issuer
    {"aud": "account"},                                     # thiếu audience vntax-backend
    {"exp": int(time.time()) - 5},                          # hết hạn
    {"exp": None},                                          # không có hạn dùng
    {"nbf": int(time.time()) + 3600},                       # chưa tới lúc dùng
    {"preferred_username": "khong-co-trong-db"},            # không có tài khoản
])
def test_token_sai_thong_tin_bi_tu_choi(sso, bad):
    assert sso.get("/api/v1/me", headers=_h(_token(**bad))).status_code == 401


def test_chu_ky_gia_hoac_thuat_toan_la_bi_tu_choi(sso):
    good = _token()
    head, body, sig = good.split(".")
    fake_body = _b64(json.dumps({"iss": ISSUER, "aud": "vntax-backend", "exp": int(time.time()) + 300,
                                 "preferred_username": "quantri"}).encode())
    for token in (f"{head}.{fake_body}.{sig}",            # sửa nội dung, giữ chữ ký cũ
                  _token(key=(N2, D2)),                    # ký bằng khóa khác
                  _token(alg="none"), _token(alg="HS256"),  # đổi thuật toán
                  f"{head}.{body}.", "a.b.c", "x" * 9000):
        assert sso.get("/api/v1/me", headers=_h(token)).status_code == 401


def test_kid_la_tai_lai_jwks_nhung_khong_lien_tuc(sso):
    for _ in range(3):
        assert sso.get("/api/v1/me", headers=_h(_token(kid="khoa-moi"))).status_code == 401
    assert len(sso.calls) == 1  # tải lại tối đa 1 lần / 60 giây


def test_khoa_tai_khoan_va_dang_xuat_lam_token_sso_cu_het_hieu_luc(sso):
    old = _token(iat=int(time.time()) - 5)
    assert sso.post("/api/v1/auth/logout", headers=_h(old)).status_code == 204
    assert sso.get("/api/v1/me", headers=_h(old)).status_code == 401           # KT01: phiên cũ không dùng lại
    assert sso.get("/api/v1/me", headers=_h(_token(iat=int(time.time()) + 1))).status_code == 200  # đăng nhập lại
    with SessionLocal() as db:
        db.get(User, "demo-researcher").is_active = False
        db.commit()
    assert sso.get("/api/v1/me", headers=_h(_token(iat=int(time.time()) + 1))).status_code == 401   # KT11


def test_tat_sso_thi_token_keycloak_khong_dung_duoc(sso, monkeypatch):
    monkeypatch.setattr(settings, "oidc_issuer", "")
    assert sso.get("/api/v1/me", headers=_h(_token())).status_code == 401
