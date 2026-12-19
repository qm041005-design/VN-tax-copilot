# SCRUM-43 — kiểm chứng bản triển khai

Bản cơ sở dùng để bắt đầu ngày 29/11/2026 là develop tại `28cf96e3b5d22d9133e5cb152cd05b940da0f0a4`. Mỗi khi đổi phiên bản demo, hãy chạy lại trên commit cần bàn giao. Đối chiếu mã đầy đủ trong `commit.txt` với `git rev-parse HEAD`. Workflow pull request có thể kiểm thử commit ghép tạm do GitHub tạo; để kiểm tra chính commit trên nhánh SCRUM-43, chọn lần chạy có sự kiện **push** của nhánh đó.

## Dựng bản demo để sử dụng

Tại thư mục gốc, trên Windows PowerShell và Docker Desktop Linux containers:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose --env-file .env -p scrum43-demo config --quiet
docker compose --env-file .env -p scrum43-demo up -d --build --wait --wait-timeout 240
docker compose --env-file .env -p scrum43-demo ps
```

Cả ba service phải healthy. Mặc định mở http://localhost:3000 và http://localhost:8000/health (status=ok, database=true). Thông tin POSTGRES_USER/PASSWORD/DB phải khớp volume đã dùng. AUTH_TOKENS chứa token:user:tenant; NEXT_PUBLIC_DEV_API_TOKEN là token demo công khai ở browser. Dùng mật khẩu URL-safe cho Compose hiện tại. Khi đổi BACKEND_PORT, cập nhật NEXT_PUBLIC_API_BASE_URL; khi đổi FRONTEND_PORT, cập nhật CORS_ORIGINS. Rebuild frontend sau khi đổi NEXT_PUBLIC_*. File .env giữ riêng trên máy. Dừng giữ dữ liệu bằng `docker compose -p scrum43-demo stop`.

## Kiểm thử triển khai, migration và phục hồi

Sau khi commit bản sửa, trong **Git Bash** tại gốc repo chạy:

```bash
bash scripts/verify-scrum43.sh
```

Script lấy mã nguồn từ Git ở đúng HEAD, tự tạo tên project Compose riêng và volume mới cho PostgreSQL. Cổng mặc định 15443/18043/13043 lần lượt dành cho DB/API/web. Có thể đặt SCRUM43_DB_PORT, SCRUM43_API_PORT và SCRUM43_WEB_PORT sang cổng trống. Script xây dựng ba service, gọi frontend, đọc health của backend và chạy smoke có dữ liệu mẫu. Sau đó nó dừng các service ghi dữ liệu, tạo dump bằng pg_dump, khôi phục vào vntax_restore43, chạy lần lượt các migration hai lần trên bản sao và so sánh đủ các dòng của bốn bảng mẫu trước/sau. Cuối lần kiểm tra script dọn project tạm. Bộ pytest trong job backend dùng PostgreSQL riêng và kiểm thử thêm việc nâng cấp schema cũ có dữ liệu.

Dòng **Evidence:** ghi thư mục log. Thành công khi exit-code.txt bằng 0, log có PASS, ba service healthy ở lần kiểm tra đầu và before.jsonl khớp after.jsonl. File dữ liệu mẫu và log này dành cho bộ demo biệt lập. Với database demo đang giữ dữ liệu thực tế, sao lưu riêng trước khi nâng cấp.

## CI và bằng chứng

Khi push nhánh feature/SCRUM-43-*, workflow chạy pytest + HTTP smoke trên PostgreSQL, lint/build frontend trên Node 22 và job Demo stack and database recovery. Trên GitHub, mở lần chạy Actions của đúng SHA. Lưu URL lần chạy, tải artifacts backend-tests-<sha> và demo-<sha>; logs của bước lint/build và HTTP smoke nằm trong cùng lần chạy. Với Jira, ghi rõ SHA, môi trường, kết quả từng job và link. Nếu một job thất bại, giữ log lần thất bại và link lần chạy lại.

## Lỗi thường gặp

- Lỗi named pipe dockerDesktopLinuxEngine: mở Docker Desktop, đợi Engine running và kiểm tra `docker info` trong PowerShell.
- Port already allocated: kiểm tra cổng đang dùng, đổi cổng và URL tương ứng như phần cấu hình.
- Backend unhealthy: xem `docker compose -p scrum43-demo logs --tail 80 db backend`, kiểm tra credentials và health của DB.
- Frontend lỗi CORS/401: đối chiếu cổng browser với CORS_ORIGINS và đối chiếu token demo rồi build lại frontend.
- Lỗi read-only file system khi exporting image: lưu công việc, kiểm tra dung lượng ổ chứa Docker và khởi động lại Docker Desktop. Giữ volume và sao lưu dữ liệu trước khi sửa ổ hoặc reset.
