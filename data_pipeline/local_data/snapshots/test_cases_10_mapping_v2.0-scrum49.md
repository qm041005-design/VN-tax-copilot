# Bảng chốt dữ liệu phục vụ 10 ca kiểm thử E2E — v2.0-scrum49

- **Snapshot đối chiếu:** `data_pipeline/local_data/snapshots/snapshot_v2.0-scrum49.json` (10/10 văn bản, 571 trang OCR, 1.676 đoạn, 0 lỗi).
- **Kế hoạch ca kiểm thử tham chiếu:** `docs/integration/SCRUM-42-TEST-PLAN.md` (`AT-01` → `AT-10`, phụ trách: Mai Hoàng Đan & Đặng Minh Quân).
- **Trạng thái:** Đề xuất ánh xạ dữ liệu từ nhóm 5 (chờ Quân và Đan xác nhận kịch bản câu hỏi chi tiết).

## 1. Đối chiếu dữ liệu cho 10 ca test (`AT-01` → `AT-10`)

| Ca test | Chức năng | Nhu cầu dữ liệu pháp luật | Dữ liệu đề xuất trong `v2.0-scrum49` | Trạng thái dữ liệu |
| :--- | :--- | :--- | :--- | :---: |
| **AT-01** | Tạo hồ sơ khách hàng | Hồ sơ thử nghiệm (VAT, kỳ thuế 2026) | Không cần trích đoạn riêng; dùng sắc thuế `VAT` khớp nhãn registry (`48/2024/QH15`, `219/2013/TT-BTC`, `26/2015/TT-BTC`) | Đủ |
| **AT-02** | Chỉnh sửa hồ sơ | Đổi tên / kỳ thuế hồ sơ | Không phụ thuộc nguồn luật (chỉ cần DB backend hoạt động) | Đủ |
| **AT-03** | Quyền truy cập hồ sơ | Cô lập giữa 2 tổ chức (A & B) | Không phụ thuộc nguồn luật (kiểm tra phân quyền tài khoản/hồ sơ) | Đủ |
| **AT-04** | Tra cứu pháp luật thuế | Câu hỏi có căn cứ (`answerable`) | **Thuế suất GTGT:** `48/2024/QH15` (hiệu lực `2025-07-01`) — vd `48/2024/QH15::D9::K1::Pa` (trang 8, Điểm a, Khoản 1, Điều 9, 48/2024/QH15); bổ sung **TNDN** `67/2025/QH15` (`67/2025/QH15::D9::K1::Pa` (trang 7, Điểm a, Khoản 1, Điều 9, 67/2025/QH15)) và `26/2015/TT-BTC` (`26/2015/TT-BTC::D1::K1::P0` (trang 2, Khoản 1, Điều 1, 26/2015/TT-BTC)) | Đủ |
| **AT-05** | Lọc sắc thuế & hiệu lực | So sánh văn bản **đã** và **chưa** có hiệu lực theo kỳ thuế | **Sắc thuế `TNCN` (PIT):** `109/2025/QH15` có `effective_date = 2026-07-01` (`109/2025/QH15::D10::K1::Pa` (trang 8, Điểm a, Khoản 1, Điều 10, 109/2025/QH15)) — chọn kỳ thuế `2025` (hoặc `as_of < 2026-07-01`) để xác minh hệ thống loại luật chưa có hiệu lực và chỉ trả `111/2013/TT-BTC` (`111/2013/TT-BTC::D9::K1::Pa` (trang 34, Điểm a, Khoản 1, Điều 9, 111/2013/TT-BTC)); đổi sang kỳ `2026` / `as_of >= 2026-07-01` để xác minh `109/2025/QH15` xuất hiện | Đủ (lưu ý `expiry_date` các TT cũ đang `null`) |
| **AT-06** | Tính chính xác trích dẫn | Đối chiếu `stable_id`, Điều/Khoản/Điểm, `source_page`, `source_url` | **Khấu trừ thuế GTGT đầu vào:** `48/2024/QH15` (`48/2024/QH15::D14::K1::Pa` (trang 13, Điểm a, Khoản 1, Điều 14, 48/2024/QH15)) hoặc **Hóa đơn điện tử:** `123/2020/NĐ-CP` (`123/2020/NĐ-CP::D10::K1::Pa` (trang 13, Điểm a, Khoản 1, Điều 10, 123/2020/NĐ-CP)) & `70/2025/NĐ-CP` (`70/2025/NĐ-CP::D1::K1::P0` (trang 1, Khoản 1, Điều 1, 70/2025/NĐ-CP)) — có đủ `source_url` cổng Chính phủ và số trang PDF chính xác | Đủ |
| **AT-07** | Câu hỏi thiếu căn cứ / trap | Câu hỏi ngoài phạm vi 10 văn bản hoặc thiếu dữ kiện | Hỏi về **thuế tiêu thụ đặc biệt / thuế xuất nhập khẩu / lệ phí trước bạ** (không có trong 10 văn bản) hoặc hỏi thuế suất GTGT nhưng cố tình bỏ trống mặt hàng/kỳ thuế để kiểm tra guardrails từ chối/hỏi làm rõ | Đủ |
| **AT-08** | Lưu & mở lại lịch sử | Lưu lại lượt tra cứu + nguồn từ AT-04/AT-06 | Dùng trực tiếp kết quả tra cứu ở **AT-04** (`48/2024/QH15` Điều 9 hoặc `67/2025/QH15`) và kiểm tra khớp `doc_code`/`source_page` sau khi F5 | Đủ |
| **AT-09** | Xuất báo cáo Word | Xuất `.docx` tiếng Việt đủ 6 phần + trích dẫn | Dùng lượt tra cứu có căn cứ đầy đủ từ **AT-04 / AT-06** (`48/2024/QH15` hoặc `123/2020/NĐ-CP`), kiểm tra hiển thị dấu tiếng Việt và `source_url` không bị trống | Đủ |
| **AT-10** | Toàn luồng tích hợp E2E | Chạy liền mạch Đăng nhập → Hồ sơ → Tra cứu → Lịch sử → Xuất Word | Kịch bản trọn luồng: Hồ sơ sắc thuế `VAT` kỳ `2026` → hỏi điều kiện khấu trừ/thuế suất theo `48/2024/QH15` (`48/2024/QH15::D9::K1::Pa`) + `26/2015/TT-BTC` → lưu lịch sử → xuất báo cáo Word | Đủ |

## 2. Lưu ý phạm vi dữ liệu cần thống nhất khi nghiệm thu
1. **Nhãn sắc thuế hóa đơn (`123/2020/NĐ-CP`, `70/2025/NĐ-CP`):** Đang gán `VAT` (để tương thích bộ lọc `VAT/CIT/PIT` của backend); khi test câu hỏi hóa đơn nên chọn hồ sơ sắc thuế `VAT`.
2. **Hiệu lực văn bản cũ (`AT-05`):** Các Thông tư cũ (`111/2013/TT-BTC`, `219/2013/TT-BTC`, `26/2015/TT-BTC`, `78/2014/TT-BTC`, `96/2015/TT-BTC`) đang để `expiry_date = null`. Do đó test loại bỏ văn bản theo thời gian ở **AT-05** nên ưu tiên kịch bản **chưa đến ngày hiệu lực** (dùng `109/2025/QH15` mốc `2026-07-01`, `67/2025/QH15` mốc `2025-10-01` hoặc `48/2024/QH15` mốc `2025-07-01`).
3. **Trạng thái duyệt chuyên gia:** Toàn bộ 10 văn bản giữ `expert_review_status = PENDING` khi nạp (theo ràng buộc bảo mật của backend importer).
