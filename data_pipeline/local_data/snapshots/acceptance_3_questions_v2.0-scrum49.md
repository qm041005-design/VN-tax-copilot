# Xác nhận dữ liệu & trích dẫn cho 3 câu hỏi nghiệm thu — v2.0-scrum49

- **Snapshot đối chiếu:** `data_pipeline/local_data/snapshots/snapshot_v2.0-scrum49.json` (nhánh `feature/05-data-legal-registry`, commit `7ebe615`).
- **Phạm vi đối chiếu OCR thủ công:** 46/571 trang (`review_v1.1_44_pages.csv` + 2 trang độ tin cậy thấp).
- **Quyết định về snapshot:** Giữ nguyên `snapshot_v2.0-scrum49.json` đã nạp backend (không tạo bản mới) vì 2 vết OCR nhỏ phát hiện ở Câu 2 và Câu 3 không làm sai nghĩa pháp lý; nếu nhóm yêu cầu sửa sạch và nạp lại DB thì sẽ tách thành bản cập nhật riêng.

---

## Câu 1: Tra cứu điều khoản — Thuế suất 0% (Điểm a Khoản 1 Điều 9 Luật 48/2024/QH15)

### 1. Danh sách đoạn căn cứ
| `stable_id` | Điều / Khoản / Điểm | Trang PDF (từ 1) | Link nguồn |
| :--- | :--- | :---: | :--- |
| `48/2024/QH15::D9::K1::Pa` | Điểm a, Khoản 1, Điều 9, `48/2024/QH15` | 8 | https://vanban.chinhphu.vn/?pageid=27160&docid=212476 |

### 2. Tóm tắt đúng phạm vi nguồn
Quy định 4 nhóm hàng hóa xuất khẩu áp dụng mức thuế suất 0%:
1. Hàng hóa từ Việt Nam bán cho tổ chức, cá nhân ở nước ngoài và được tiêu dùng ở ngoài Việt Nam.
2. Hàng hóa từ nội địa Việt Nam bán cho tổ chức trong khu phi thuế quan và được tiêu dùng trong khu phi thuế quan phục vụ trực tiếp cho hoạt động sản xuất xuất khẩu.
3. Hàng hóa đã bán tại khu vực cách ly cho cá nhân (người nước ngoài hoặc người Việt Nam) đã làm thủ tục xuất cảnh.
4. Hàng hóa đã bán tại cửa hàng miễn thuế.

### 3. Trạng thái đối chiếu OCR
- Trang **8** **đã đối chiếu trực tiếp với PDF gốc** (`luat48.pdf`, trang 8): khớp đủ 4 nhóm hàng hóa, không có lỗi OCR.
- Kiểm tra trực tiếp nội dung trong snapshot: văn bản sạch, không phát hiện lỗi chính tả/dấu tiếng Việt.

### 4. Nguồn / thông tin còn thiếu
- **Đủ dữ liệu** để trả lời đúng phạm vi câu hỏi.

---

## Câu 2: Tình huống khấu trừ GTGT đầu vào — Tháng 8/2025 (DN giả lập A)

### 1. Danh sách đoạn căn cứ trong `v2.0-scrum49`
**a) Luật Thuế GTGT `48/2024/QH15` (hiệu lực `2025-07-01`)** — Nguồn: https://vanban.chinhphu.vn/?pageid=27160&docid=212476

| `stable_id` | Điều / Khoản / Điểm | Trang PDF (từ 1) | Nội dung chính |
| :--- | :--- | :---: | :--- |
| `48/2024/QH15::D14::K1::Pa` | Điểm a, Khoản 1, Điều 14 | 13 | Nguyên tắc khấu trừ toàn bộ HHDV dùng cho SXKD chịu thuế GTGT |
| `48/2024/QH15::D14::K1::Pb` | Điểm b, Khoản 1, Điều 14 | 13 | Trường hợp dùng đồng thời cho chịu thuế & không chịu thuế (hạch toán riêng / phân bổ theo doanh thu) |
| `48/2024/QH15::D14::K1::Pđ` | Điểm đ, Khoản 1, Điều 14 | 14 | Kỳ kê khai, khấu trừ theo tháng/quý phát sinh |
| `48/2024/QH15::D14::K2::Pa` | Điểm a, Khoản 2, Điều 14 | 15 | Điều kiện có hóa đơn GTGT mua HHDV hoặc chứng từ nộp thuế GTGT khâu nhập khẩu / thay phía nước ngoài |
| `48/2024/QH15::D14::K2::Pb` | Điểm b, Khoản 2, Điều 14 | 15 | Điều kiện có chứng từ thanh toán không dùng tiền mặt (trừ trường hợp đặc thù theo quy định của Chính phủ) |
| `48/2024/QH15::D14::K3::P0` | Khoản 3, Điều 14 | 15 | Không đáp ứng khoản 1, 2 hoặc hóa đơn/chứng từ lập từ hành vi bị nghiêm cấm thì không được khấu trừ |
| `48/2024/QH15::D14::K4::P0` | Khoản 4, Điều 14 | 15 | Chính phủ quy định chi tiết Điều này |

**b) Văn bản liên quan về hóa đơn đang có hiệu lực tại tháng 8/2025 trong snapshot:**
- `123/2020/NĐ-CP` (hiệu lực `2022-07-01`): https://vanban.chinhphu.vn/?pageid=27160&docid=201365
- `70/2025/NĐ-CP` (hiệu lực `2025-06-01`, sửa đổi bổ sung `123/2020/NĐ-CP`): https://vanban.chinhphu.vn/?pageid=27160&docid=213179

### 2. Trạng thái đối chiếu OCR
- Toàn bộ Điều 14 (trang **13, 14, 15**) **đã đối chiếu trực tiếp với PDF gốc** (luat48.pdf, trang 13–15): khớp đúng số trang và nội dung.
- Nội dung nhìn chung sạch, riêng `48/2024/QH15::D14::K1::Pb` (trang 13) có lẫn 1 dòng header Công báo ở giữa đoạn (`90 CÔNG BÁO/Số 1527 + 1528/Ngày 29-12-2024`), không làm sai nghĩa pháp lý.

### 3. Thông tin còn thiếu từ tình huống DN A (cần kiểm tra trước khi kết luận)
- Nguyên liệu mua trong nước hay nhập khẩu; đã có hóa đơn GTGT hợp pháp hoặc chứng từ nộp thuế GTGT khâu nhập khẩu chưa?
- Đã có chứng từ thanh toán không dùng tiền mặt chưa (hoặc có thuộc trường hợp đặc thù theo quy định của Chính phủ không)?
- Nguyên liệu dùng 100% cho hàng hóa chịu thuế hay dùng chung cho cả hoạt động không chịu thuế?
- Hóa đơn/chứng từ có phát sinh từ hành vi bị nghiêm cấm (Khoản 3 Điều 14) không?

### 4. Nguồn pháp lý còn thiếu trong `v2.0-scrum49` (đánh dấu chờ bổ sung)
- **Thiếu Nghị định quy định chi tiết thi hành Luật `48/2024/QH15`** và Thông tư hướng dẫn mới có hiệu lực từ `01/07/2025` (để đối chiếu các trường hợp đặc thù về thanh toán không dùng tiền mặt tại Điểm b Khoản 2 & Khoản 4 Điều 14).
- Hai thông tư GTGT hiện có trong snapshot (`219/2013/TT-BTC`, `26/2015/TT-BTC`) là văn bản hướng dẫn Luật cũ, không đủ thay thế văn bản hướng dẫn chi tiết Luật `48/2024/QH15` tại mốc tháng 8/2025.

---

## Câu 3: Hiệu lực và kỳ áp dụng — Luật 109/2025/QH15 (Khoản 1–2 Điều 29)

### 1. Danh sách đoạn căn cứ
| `stable_id` | Điều / Khoản / Điểm | Trang PDF (từ 1) | Link nguồn |
| :--- | :--- | :---: | :--- |
| `109/2025/QH15::D29::K1::P0` | Khoản 1, Điều 29, `109/2025/QH15` | 14 | https://vanban.chinhphu.vn/?pageid=27160&docid=216495 |
| `109/2025/QH15::D29::K2::P0` | Khoản 2, Điều 29, `109/2025/QH15` | 15 | https://vanban.chinhphu.vn/?pageid=27160&docid=216495 |

### 2. Tóm tắt đúng phạm vi nguồn
- **Ngày hiệu lực chung (Khoản 1):** Từ ngày **01/07/2026**, trừ trường hợp quy định tại khoản 2.
- **Kỳ áp dụng với tiền lương, tiền công của cá nhân cư trú (Khoản 2):** Áp dụng từ **kỳ tính thuế năm 2026** (cùng với thu nhập từ kinh doanh của cá nhân cư trú).

### 3. Trạng thái đối chiếu OCR
- `109/2025/QH15::D29::K1::P0` (trang 14): **đã đối chiếu trực tiếp với PDF gốc** (`luat109-2025.pdf`, trang 14), nội dung sạch.
- `109/2025/QH15::D29::K2::P0` (trang 15): **đã đối chiếu OCR thủ công** (`109/2025/QH15` rà trang `1, 4, 8, 10, 15`). Có 1 lỗi dấu nhẹ `"kỳ tính thuê năm 2026"` (thiếu dấu sắc ở chữ `"thuế"`), không làm sai nghĩa.

### 4. Nguồn / thông tin còn thiếu
- **Đủ dữ liệu** để trả lời trực tiếp.
- **Lưu ý metadata:** Ở cấp văn bản, `effective_date` của `109/2025/QH15` đang ghi `2026-07-01` (theo Khoản 1), chưa tách riêng ngoại lệ áp dụng từ kỳ tính thuế năm 2026 của Khoản 2.