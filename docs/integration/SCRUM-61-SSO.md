# SCRUM-61 · Dựng Keycloak và kiểm tra bốn tài khoản demo

Bản demo cá nhân dùng Keycloak 26.8.3 và PostgreSQL 16 riêng cho Keycloak. Máy chạy Docker Desktop phục vụ Keycloak qua http://localhost:8080. Dữ liệu người dùng và đăng ký OTP được lưu trong volume PostgreSQL của project Compose `thtax-scrum61`.

## Khởi động trên Windows

1. Mở Docker Desktop, đợi **Engine running**. Mở PowerShell tại thư mục chứa `compose.sso.yml`.
2. Chạy `& .\scripts\Start-Scrum61.ps1`. Nếu Windows chặn vì tệp vừa tải về, xem nội dung bằng `Get-Content .\scripts\Start-Scrum61.ps1` trước. Với máy cá nhân cho phép chạy script cục bộ, có thể dùng `Unblock-File .\scripts\Start-Scrum61.ps1` sau khi đã xem. Tuân theo chính sách PowerShell của máy.
3. Đợi dòng `Keycloak ready: http://localhost:8080/realms/thtax`. Mở http://localhost:8080/realms/thtax/account/ và bấm **Sign in** nếu được hỏi.
4. Mở riêng tệp mật khẩu trên máy bằng `notepad "$env:LOCALAPPDATA\TH-TAX\SCRUM-61\bootstrap.env"`. Chọn dòng ứng với tài khoản, lấy toàn bộ phần sau dấu bằng đầu tiên. Tệp này nằm ngoài Git. Mỗi tài khoản có mật khẩu ngẫu nhiên riêng. Chỉ chuyển mật khẩu tạm cho người giữ tài khoản qua kênh riêng.

| Tên đăng nhập Keycloak | Vai trò TH-TAX | Dòng mật khẩu tạm |
|---|---|---|
| demo-researcher | researcher · chuyên viên tra cứu | TH_DEMO_RESEARCHER_PASSWORD |
| demo-reviewer | reviewer · chuyên gia thẩm định | TH_DEMO_REVIEWER_PASSWORD |
| demo-admin | admin · quản trị ứng dụng | TH_DEMO_ADMIN_PASSWORD |
| demo-auditor | auditor · kiểm tra, chỉ xem | TH_DEMO_AUDITOR_PASSWORD |

Người giữ tài khoản đổi mật khẩu tạm và đăng ký thiết bị OTP ở lần đầu. Quét QR trong ứng dụng xác thực rồi nhập mã sáu chữ số. Chụp kết quả sau khi đăng nhập và che thông tin cá nhân. Giữ QR, mã OTP, JWT và tệp mật khẩu ngoài báo cáo. Tài khoản vận hành Keycloak là `bootstrap-admin` ở realm `master`; `demo-admin` thuộc realm ứng dụng `thtax`.

## Kiểm tra và ghi bằng chứng

- Xác nhận tài liệu khám phá OIDC trả về đúng issuer bằng lệnh bên dưới.
- Với mỗi người dùng, thử một phiên trình duyệt mới để kiểm tra luồng mật khẩu rồi OTP. Sau khi đăng ký thiết bị, ở phiên mới nhập thử một mã sai (bị từ chối) rồi nhập mã đúng (đăng nhập được). Mở lại trang tài khoản trong cùng phiên để kiểm tra phiên SSO được giữ.
- Kiểm tra lại một tài khoản đã đăng ký sau khi khởi động lại. Người giữ tài khoản dùng mật khẩu đã đổi và thiết bị OTP đã đăng ký.
- Ghi SHA từ `git rev-parse HEAD` ở nhánh đã commit, ngày giờ, phiên bản Keycloak, trạng thái dịch vụ và kết quả từng vai trò. Chỉ đánh dấu tích hợp TH-TAX đạt khi đăng nhập từ frontend, nhận callback và API áp đúng quyền cho các tài khoản.

```powershell
$secrets = Join-Path $env:LOCALAPPDATA 'TH-TAX\SCRUM-61\bootstrap.env'
$argsSso = @('compose', '--env-file', $secrets, '-p', 'thtax-scrum61', '-f', 'compose.sso.yml')
(Invoke-RestMethod 'http://localhost:8080/realms/thtax/.well-known/openid-configuration').issuer
docker @argsSso ps
docker @argsSso logs --tail 40 keycloak
docker @argsSso restart keycloak
```

Sau khi restart, đợi issuer trả lời rồi đăng nhập lại. Tệp realm được nhập khi khởi tạo lần đầu. Keycloak bỏ qua import cho realm đã tồn tại. Việc chỉnh JSON hoặc sửa tệp mật khẩu tạm sau lần đầu không cập nhật người dùng đã có. Muốn đặt lại mật khẩu của một tài khoản demo, vào Admin Console, chọn đúng realm và đúng người dùng. Giữ volume và tệp mật khẩu để chạy lại trên máy này.

## Thông số bàn giao

| Thông số | Giá trị thử trên máy cá nhân |
|---|---|
| Realm / issuer | thtax · http://localhost:8080/realms/thtax |
| Discovery | http://localhost:8080/realms/thtax/.well-known/openid-configuration |
| JWKS | lấy từ trường jwks_uri của discovery |
| Frontend | vntax-frontend · public client · Authorization Code + PKCE S256 |
| Callback đề xuất cho Phước | http://localhost:3000/auth/callback |
| Origin trình duyệt | http://localhost:3000 |
| Audience của API đề xuất cho Luân | vntax-backend |
| Định danh người dùng | preferred_username khớp user_id trong bảng users |

**Luân** đối chiếu chữ ký access token bằng JWKS, issuer, audience và thời hạn, sau đó tra user_id, trạng thái hoạt động và quyền trong DB ứng dụng. Bốn bản ghi cùng tên cần được tạo trong DB ứng dụng theo cơ chế quản trị của backend. Khi backend chạy trong Compose cùng project, có thể lấy JWKS nội bộ từ `http://keycloak:8080/realms/thtax/protocol/openid-connect/certs`; vẫn kiểm tra issuer theo URL bên ngoài ở bảng trên. **Phước** nối callback, dùng PKCE S256, state và nonce qua thư viện OIDC cho SPA, rồi gửi access token tới API. Luân và Phước có thể đổi audience hoặc callback cùng nhau ở cả hai đầu trước khi chạy bản chung.

## Ghép vào bản tích hợp

Đặt tệp Compose, tệp realm, script PowerShell và tài liệu này vào cây mã nguồn (xem danh sách trong gói). Khi repo có `.env` hợp lệ cho database, backend và frontend, chạy từ gốc repo. Dùng cùng tên project và volume như lần dựng thử. Kiểm tra các cổng 3000, 8000 và 8080 còn dùng được trên máy. Nếu một bản demo khác đang dùng cổng, chọn cấu hình phù hợp trước khi chạy.

```powershell
$secrets = Join-Path $env:LOCALAPPDATA 'TH-TAX\SCRUM-61\bootstrap.env'
$stack = @('compose', '--env-file', '.env', '--env-file', $secrets, '-p', 'thtax-scrum61', '-f', 'docker-compose.yml', '-f', 'compose.sso.yml')
docker @stack config --quiet
if ($LASTEXITCODE -ne 0) { throw 'Kiem tra lai cau hinh Compose.' }
docker @stack up -d
docker @stack ps
```

Cho máy demo dùng chung qua Internet, chọn hostname HTTPS thực tế: trình duyệt mọi người và backend phải thống nhất issuer. Đổi `KC_HOSTNAME`, callback, web origin sang URL đã chọn và kết thúc TLS tại reverse proxy hoặc Keycloak. Giới hạn truy cập quản trị và giữ cổng PostgreSQL của Keycloak trong mạng Docker. Cơ sở dữ liệu Keycloak cũng cần được đưa vào bài kiểm tra backup/restore vì chứa cấu hình realm và thông tin MFA. Bảo vệ bản sao lưu như dữ liệu nhạy cảm.

Tài liệu của Luân: backend/SSO_MFA.md tại nhánh feature/08-backend-matter-services. Hướng dẫn Keycloak: https://www.keycloak.org/server/importExport và https://www.keycloak.org/docs/latest/server_admin/.
