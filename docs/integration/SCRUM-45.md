# SCRUM-45 · Demo có AI và dữ liệu

## Chạy demo trên Windows

Mở PowerShell ở thư mục của nhánh SCRUM-45, bật Docker Desktop và đợi Engine running.
Các lệnh dưới đây dùng project riêng và volume riêng. Đặt các giá trị dưới đây vào .env nếu cổng mặc định đang bận.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Dùng cùng một bộ cổng trong toàn bộ cấu hình.

```dotenv
POSTGRES_DB=vntax_demo45
DB_PORT=15445
BACKEND_PORT=18045
FRONTEND_PORT=13045
CORS_ORIGINS=http://localhost:13045,http://127.0.0.1:13045
NEXT_PUBLIC_API_BASE_URL=http://localhost:18045/api/v1
```

Giữ mặc định AI tắt khi nạp dữ liệu mẫu. Lệnh smoke sau chỉ dùng cho DB demo riêng có tên vntax_demo45, sử dụng token demo trong backend và tạo hồ sơ mẫu. Mỗi lần chạy sẽ tạo một hồ sơ mới.

```powershell
docker compose -p scrum45 config --quiet
docker compose -p scrum45 up -d --build --wait
docker compose -p scrum45 exec -T backend sh -c 'export SMOKE_API_TOKEN=${AUTH_TOKENS%%:*}; exec python scripts/smoke_public_source.py --confirm-test-database vntax_demo45'
docker compose -p scrum45 ps
```

Trên máy chạy Docker, mở giao diện http://localhost:13045 và kiểm tra backend tại http://localhost:18045/health. Compose hiện gắn cổng vào loopback. Các địa chỉ localhost chỉ dùng trên máy đó. Bàn giao URL thật nếu nhóm triển khai trên máy chủ.

## Bật provider thật khi có endpoint được nhóm cho phép

Trong .env ở gốc repository, đặt các biến sau. Điền endpoint HTTPS tương thích Chat Completions JSON mode, model và key của nhóm trực tiếp vào .env. Giữ key trong backend. Tránh đưa nội dung .env hoặc kết quả docker compose config đầy đủ vào log.

```dotenv
RESEARCH_ASSESSOR=ai_engine.guardrails.llm_assessor:assess
RESEARCH_COMPLETION=ai_engine.providers.chat_json:complete
RESEARCH_AI_ENABLED=true
RESEARCH_AI_URL=
RESEARCH_AI_MODEL=
RESEARCH_AI_API_KEY=
RESEARCH_AI_TIMEOUT=30
RESEARCH_AI_MAX_TOKENS=4096
```

```powershell
docker compose -p scrum45 up -d --wait backend
docker compose -p scrum45 exec -T backend python -c "from ai_engine.providers.chat_json import ChatConfig; from app.api.v1.research import research_callbacks; assert all(map(callable,research_callbacks())); ChatConfig.from_env(); print('Provider configuration OK')"
```

Bước trên xác nhận cấu hình mà không gửi request. Muốn kiểm tra dịch vụ AI thật, tra cứu bằng một hồ sơ demo và ghi nhận trạng thái thực tế. Guardrails có thể yêu cầu thêm dữ kiện hoặc từ chối khi thiếu căn cứ. CI kiểm thử provider bằng dữ liệu mô phỏng.

## Log, migration và khôi phục

Chạy `git rev-parse HEAD` và giữ mã này cùng địa chỉ demo. Push nhánh feature/SCRUM-45-ai-demo, mở Actions và chọn lượt push đúng SHA. Job backend lưu kết quả pytest. Job demo dựng ba dịch vụ, kiểm tra cấu hình AI, nạp dữ liệu mẫu, sao lưu vào dump, phục hồi vào DB riêng, chạy toàn bộ migration hai lần và so sánh các dòng dữ liệu. Tải hai artifacts và gắn link run vào Jira. Để chạy lại bài kiểm chứng cục bộ, dùng Git Bash tại gốc repo và chạy `bash scripts/verify-scrum43.sh`. Lệnh tự ghi thư mục Evidence. Hướng dẫn bảo trì và xử lý lỗi chi tiết ở [SCRUM-43](SCRUM-43.md).

Kết thúc buổi demo bằng `docker compose -p scrum45 stop`. Khởi động lại bằng `docker compose -p scrum45 start`.
