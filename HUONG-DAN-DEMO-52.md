# THTax – bản tích hợp riêng 52

Chạy **Mo-GPT.cmd** trong thư mục này trên Windows với Docker Desktop, Node.js và npm. Mở http://127.0.0.1:13052/ để dùng đúng địa chỉ chuyển hướng SSO. Backend chạy ở http://127.0.0.1:18052/health và Keycloak ở http://127.0.0.1:18082. Các dịch vụ chỉ lắng nghe trên máy này.

## Cài trên Windows lần đầu

1. Cài Git, Docker Desktop (Linux containers, Compose v2) và Node.js 24 kèm npm. Mở Docker Desktop và đợi Docker sẵn sàng.
2. Mở PowerShell trong thư mục cha rồi chạy hai lệnh sau. Nếu đã có mã nguồn của nhánh này, chuyển thẳng sang bước 3.

```powershell
git clone --single-branch --branch integration/week10-demo https://github.com/qm041005-design/VN-tax-copilot.git thtax-demo52
cd thtax-demo52
```

3. Mở **Mo-GPT.cmd** trong thư mục vừa tải. Để chương trình tự tạo `.env` và mật khẩu riêng. Không sao chép `.env.example` thành `.env` hoặc lấy `.env` từ máy người khác. Lần đầu cần Internet để tải thư viện, Docker image và mô hình. Đợi thông báo **Demo 52 ready** rồi dùng trang tự mở.
4. Đăng nhập bằng **chuyenvien** với mật khẩu ở dòng **LOCAL_RESEARCHER_PASSWORD** trong `.env` tại thư mục gốc. Có thể mở bằng Notepad. Chỉ lấy phần sau dấu bằng. Mỗi máy có mật khẩu khác nhau.

| Vai trò | Tên đăng nhập nội bộ | Dòng chứa mật khẩu trong .env |
| --- | --- | --- |
| Chuyên viên | chuyenvien | LOCAL_RESEARCHER_PASSWORD |
| Thẩm định | thamdinh | LOCAL_REVIEWER_PASSWORD |
| Quản trị | quantri | LOCAL_ADMIN_PASSWORD |
| Kiểm toán | kiemtoan | LOCAL_AUDITOR_PASSWORD |

Các cổng 13052, 18052, 15452 và 18082 cần trống khi cài lần đầu. Mỗi máy chạy một bản 52. Không xóa file cấu hình đã dùng để tạo cơ sở dữ liệu. Nếu gặp lỗi, gửi tên bước, thông báo lỗi đã che thông tin riêng và phiên bản Node/Docker cho Quân. Không gửi file cấu hình hoặc chụp mật khẩu.

## Đăng nhập và thử

- Dùng tài khoản nội bộ chuyenvien, thamdinh, quantri hoặc kiemtoan. Máy của Quân dùng mật khẩu bản 51. Máy mới tự sinh mật khẩu trong LOCAL_*_PASSWORD của .env.
- Khi thử đăng nhập công ty, chọn **Đăng nhập SSO và OTP**. Dùng demo-researcher, demo-reviewer, demo-admin hoặc demo-auditor. Xem mật khẩu tạm tại TH_DEMO_RESEARCHER_PASSWORD, TH_DEMO_REVIEWER_PASSWORD, TH_DEMO_ADMIN_PASSWORD hoặc TH_DEMO_AUDITOR_PASSWORD trong .env tương ứng. Làm theo hướng dẫn đăng ký OTP và đổi mật khẩu trong Keycloak. Đây là tài khoản riêng, có lịch sử riêng. Không chia sẻ .env hay mã QR.
- Tạo hồ sơ giả lập. Bấm **Tài liệu** cạnh **Lịch sử** để tải lên, tìm nội dung, tải xuống hoặc xóa PDF/DOCX khi có quyền. Tìm trong hồ sơ tách biệt với tìm luật. Tệp đính kèm chưa tự đưa vào câu hỏi GPT.
- Có thể thử hỏi “Theo khoản 2 Điều 9 Luật số 48/2024/QH15, văn bản liệt kê các nhóm hàng hóa, dịch vụ nào? Chỉ tóm tắt nội dung điều khoản, kèm nguồn.” Mỗi lượt hỏi dùng GPT thật có thể phát sinh phí. Chỉ dùng dữ liệu giả lập.

## Cấu hình

Bản 52 dùng dự án Docker thtax52, cơ sở dữ liệu riêng và dữ liệu pháp luật v2.2. Tên người dùng PostgreSQL có thể giống bản 51 nhưng volume và mật khẩu khác nhau. Không sao chép lịch sử hoặc tệp khách hàng bản trước.

Lần chạy đầu cần Internet để tải Docker image, thư viện và mô hình tìm kiếm. Máy mới không có API key thì GPT mặc định tắt. Cấu hình RESEARCH_AI_API_KEY và RESEARCH_AI_ENABLED=true trong .env cục bộ rồi mở lại Mo-GPT.cmd. Không gửi .env cho nhóm.

RETRIEVAL_MODE=hybrid dùng BM25 và tìm theo ngữ nghĩa. Chế độ hybrid_rerank cần tải thêm mô hình và tốn nhiều tài nguyên hơn, chưa được kiểm thử trên máy này.

Sau khi đổi mã nguồn, chạy trong PowerShell tại thư mục này

    .\Start-Demo52.ps1 -Rebuild

Để dừng các dịch vụ Docker của riêng bản này mà vẫn giữ dữ liệu

    docker compose -p thtax52 -f docker-compose.yml -f compose.sso.yml stop

Giao diện tĩnh được phục vụ riêng bằng Node.js. Nếu đóng Docker, cần mở lại Mo-GPT.cmd để khởi động các dịch vụ trước khi sử dụng.
