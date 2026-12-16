# SSO + MFA (RFP SEC 01) – ghi chú tích hợp, làm cùng Phúc

**Hiện tại (demo):** đăng nhập bằng tên + mật khẩu (`POST /api/v1/auth/login`), tài khoản trong bảng `users`, quản trị tạo/khóa/đổi vai trò qua `/api/v1/admin/*`. **Chưa có SSO, chưa có MFA.**

## Hướng tích hợp đề xuất: Keycloak (mã nguồn mở, chạy bằng Docker)

1. **Phúc:** thêm service `keycloak` vào `docker-compose.yml`, tạo realm `thtax`, client `vntax-frontend` (OIDC, Authorization Code + PKCE).
   - Bật **MFA**: Authentication → bắt buộc OTP (Google Authenticator / Microsoft Authenticator). Backend không phải tự làm MFA.
   - Khi công ty dùng thật: Keycloak nối tiếp với hệ thống đăng nhập của công ty (Microsoft Entra ID / Google Workspace) qua "Identity Providers". Nhân viên dùng tài khoản công ty.
2. **Frontend (Phước):** nút "Đăng nhập bằng tài khoản công ty" → chuyển sang Keycloak → nhận `access_token` (JWT) → gửi `Authorization: Bearer <JWT>` như hiện tại.
3. **Backend (Luân):** trong `app/core/security.py`, `get_current_user` nhận thêm JWT của Keycloak:
   - kiểm chữ ký bằng khóa công khai của realm (JWKS), `iss`, `aud`, `exp`;
   - `preferred_username` → `user_id`; tìm trong bảng `users` (vẫn dùng `is_active`, `roles` và quyền hồ sơ như cũ);
   - các API khác **không đổi**: phân quyền, cấp quyền hồ sơ, nhật ký giữ nguyên.
   - Cần thêm thư viện kiểm JWT (vd `PyJWT[crypto]`).

## Ước lượng

| Việc | Ai | Thời gian |
|---|---|---|
| Keycloak trong compose + realm + MFA OTP | Phúc | ~1 ngày |
| Backend nhận JWT Keycloak + test | Luân | ~0,5–1 ngày |
| Nút đăng nhập SSO trên giao diện | Phước | ~0,5 ngày |

Nếu không kịp trước demo: dùng tài khoản demo (mật khẩu) và ghi rõ SSO/MFA là phần còn thiếu, đã có thiết kế ở trên.
