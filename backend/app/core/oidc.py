"""
app/core/oidc.py  –  NHẬN TOKEN ĐĂNG NHẬP SSO + MFA TỪ KEYCLOAK (RFP SEC 01, SCRUM-61)
====================================================================================
Frontend đăng nhập ở Keycloak (mật khẩu + mã OTP), nhận access token (JWT ký RS256) rồi gửi
"Authorization: Bearer <token>" tới API. Backend kiểm:
    1. chữ ký bằng khóa công khai lấy từ JWKS của Keycloak,
    2. issuer, audience, hạn dùng,
    3. preferred_username phải là tài khoản có trong bảng users, chưa khóa, chưa đăng xuất sau khi token được cấp.
Vai trò và quyền hồ sơ lấy từ DB của ứng dụng (quản trị đổi ở /admin), không lấy vai trò trong token.
MFA do Keycloak bắt buộc (luồng thtax-browser), backend không tự hỏi mã OTP.
Kiểm chữ ký RS256 bằng thư viện chuẩn (so nguyên khối PKCS#1 v1.5), không cần cài thêm gói.
"""
import base64
import binascii
import hashlib
import hmac
import json
import logging
import threading
import time
import urllib.request
from datetime import timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.user import User

log = logging.getLogger(__name__)
_SHA256_DIGEST_INFO = bytes.fromhex("3031300d060960864801650304020105000420")  # tiền tố DER của SHA-256 (RFC 8017)
_keys: dict[str, tuple[int, int]] = {}
_fetched_at = 0.0
_lock = threading.Lock()


def enabled() -> bool:
    return bool(settings.oidc_issuer)


def _b64d(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


def _fetch_jwks() -> dict[str, tuple[int, int]]:
    url = settings.oidc_jwks_url or settings.oidc_issuer.rstrip("/") + "/protocol/openid-connect/certs"
    with urllib.request.urlopen(url, timeout=5) as resp:  # URL lấy từ cấu hình server, không từ client
        data = json.load(resp)
    return {k["kid"]: (int.from_bytes(_b64d(k["n"]), "big"), int.from_bytes(_b64d(k["e"]), "big"))
            for k in data.get("keys", []) if k.get("kty") == "RSA" and k.get("use", "sig") == "sig" and k.get("kid")}


def _key(kid: str) -> tuple[int, int] | None:
    """Khóa theo kid; Keycloak đổi khóa thì tải lại JWKS, nhưng không quá 1 lần / 60 giây."""
    global _keys, _fetched_at
    with _lock:
        if kid not in _keys and time.time() - _fetched_at > 60:
            _fetched_at = time.time()
            try:
                _keys = _fetch_jwks()
            except (OSError, ValueError, KeyError) as exc:
                log.warning("Không tải được JWKS của Keycloak: %s", exc)
        return _keys.get(kid)


def rs256_ok(key: tuple[int, int], signed: bytes, sig: bytes) -> bool:
    n, e = key
    size = (n.bit_length() + 7) // 8
    if len(sig) != size or int.from_bytes(sig, "big") >= n or size < 62:
        return False
    got = pow(int.from_bytes(sig, "big"), e, n).to_bytes(size, "big")
    want = (b"\x00\x01" + b"\xff" * (size - 54) + b"\x00" + _SHA256_DIGEST_INFO + hashlib.sha256(signed).digest())
    return hmac.compare_digest(got, want)


def user_from_sso_token(db: Session, token: str) -> User | None:
    """Token SSO hợp lệ -> User trong DB; sai bất kỳ điều gì -> None (API trả 401)."""
    if not enabled() or len(token) > 8192 or token.count(".") != 2:
        return None
    head, body, sig = token.split(".")
    try:
        header, claims, signature = json.loads(_b64d(head)), json.loads(_b64d(body)), _b64d(sig)
    except (ValueError, binascii.Error, RecursionError):
        return None
    if not isinstance(header, dict) or not isinstance(claims, dict) or header.get("alg") != "RS256":
        return None  # chỉ nhận RS256, chặn "alg": "none" / HS256 giả mạo
    key = _key(str(header.get("kid", "")))
    if key is None or not rs256_ok(key, f"{head}.{body}".encode(), signature):
        return None
    now, aud = time.time(), claims.get("aud")
    if (claims.get("iss") != settings.oidc_issuer
            or settings.oidc_audience not in (aud if isinstance(aud, list) else [aud])
            or type(claims.get("exp")) is not int or claims["exp"] < now
            or (type(claims.get("nbf")) is int and claims["nbf"] > now + 60)):
        return None
    name = claims.get("preferred_username")
    user = db.get(User, name) if isinstance(name, str) and len(name) <= 64 else None
    if user is None or not user.is_active:
        return None
    if user.logged_out_at is not None:
        out = user.logged_out_at.replace(tzinfo=user.logged_out_at.tzinfo or timezone.utc).timestamp()
        if type(claims.get("iat")) is not int or claims["iat"] < int(out):
            return None
    return user
