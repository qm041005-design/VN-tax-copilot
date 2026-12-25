# SSO + MFA (RFP SEC 01) – Keycloak của Phúc (SCRUM-61) nối vào backend

**Trạng thái:** backend đã nhận được token Keycloak (`app/core/oidc.py`, test `tests/test_scrum61_sso.py`).
Đăng nhập mật khẩu (`POST /api/v1/auth/login`) vẫn chạy song song cho máy chưa dựng Keycloak.

## Luồng

1. **Frontend (Phước):** nút "Đăng nhập bằng tài khoản công ty" → chuyển sang Keycloak (client `vntax-frontend`,
   Authorization Code + PKCE S256, callback `http://localhost:3000/auth/callback`).
2. **Keycloak (Phúc):** hỏi mật khẩu + mã OTP (luồng `thtax-browser`), trả `access_token` (JWT RS256) có audience `vntax-backend`.
3. Frontend gửi `Authorization: Bearer <access_token>` cho mọi API như hiện tại. Token Keycloak sống ngắn (mặc định 5 phút):
   dùng refresh token của thư viện OIDC để lấy token mới.
4. **Backend (Luân):** kiểm chữ ký bằng JWKS của realm, `iss`, `aud`, `exp`, `nbf`; chỉ nhận `RS256`.
   `preferred_username` phải trùng `user_id` trong bảng `users`, tài khoản chưa khóa.
   **Vai trò và quyền hồ sơ lấy từ DB của ứng dụng**, không lấy vai trò trong token (quản trị đổi ở `/admin`).
5. **Đăng xuất:** frontend gọi `POST /api/v1/auth/logout` (token SSO cấp trước lúc đó bị từ chối, KT01) rồi gọi
   logout của Keycloak để đóng phiên bên đó.

## Cấu hình backend (`.env`)

| Biến | Giá trị bản demo |
|---|---|
| `OIDC_ISSUER` | `http://localhost:8080/realms/thtax` (phải trùng `iss` trong token; bỏ trống = tắt SSO) |
| `OIDC_AUDIENCE` | `vntax-backend` |
| `OIDC_JWKS_URL` | Bỏ trống nếu backend chạy ngoài Docker. Backend trong Docker cùng Keycloak: `http://keycloak:8080/realms/thtax/protocol/openid-connect/certs` |

Phúc thêm 3 biến này vào phần `environment` của service `backend` trong `docker-compose.yml` / `compose.sso.yml`.

## Tạo 4 tài khoản trong DB ứng dụng

Keycloak lo mật khẩu và OTP; DB ứng dụng lo vai trò. Quản trị tạo 4 tài khoản cùng tên qua `POST /api/v1/admin/users`
(mật khẩu nhập bất kỳ, chỉ dùng khi đăng nhập không qua SSO):

| `user_id` | `roles` |
|---|---|
| `demo-researcher` | `["researcher"]` |
| `demo-reviewer` | `["reviewer"]` |
| `demo-admin` | `["admin"]` |
| `demo-auditor` | `["auditor"]` |

Sau đó quản trị cấp quyền hồ sơ như bình thường (`PUT /admin/matters/{id}/access/{user_id}`).

## Kiểm tra nhanh

- Đăng nhập Keycloak → gọi `GET /api/v1/me` bằng access token → **200**, đúng vai trò trong DB.
- Sửa 1 ký tự token, token hết hạn, token của realm khác, tài khoản bị khóa → **401**.
- `POST /api/v1/auth/logout` → dùng lại token cũ → **401**; đăng nhập lại → **200**.

## Khi công ty dùng thật

Keycloak nối tiếp hệ thống đăng nhập của công ty (Microsoft Entra ID / Google Workspace) qua "Identity Providers";
backend không phải sửa. Cần HTTPS và hostname chung để issuer trong token trùng `OIDC_ISSUER`.
