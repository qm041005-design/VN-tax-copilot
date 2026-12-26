# Bàn giao Legal Registry v2.2

[snapshot_v2.2.json](snapshot_v2.2.json) · [coverage_v2.2.md](coverage_v2.2.md) · [issues_v2.2.json](issues_v2.2.json)

- SHA-256 của snapshot với xuống dòng LF là `4ac2d7769dfb05e1d448e7951b11dc842d70bd2a24eaaccef5ea6ba6585c8d42`.
- Nền `v2.1-scrum58` giữ nguyên 10 văn bản, 1.676 đoạn, mã đoạn và trang nguồn. Hai tệp TXT và manifest của Thanh đến từ commit `3dc7212` trên nhánh `feature/scrum-59-retrieval-optimization`. SHA-256 của từng tệp TXT khớp manifest gốc.
- Bản tích hợp có 12 văn bản, 2.028 đoạn và 0 văn bản lỗi. Bổ sung 283 đoạn của Nghị định 181 và 69 đoạn của Thông tư 69. Bộ tách cũ tính 95 đoạn cho Thông tư 69 vì 26 mục thuộc phụ lục sau phần ký tên bị gộp vào Điều 10. Phụ lục vẫn có trong tệp TXT nguồn để đối chiếu.
- Đã kiểm chứng trang bắt đầu cho 17 đoạn bổ sung trên bản PDF Công báo. 335 đoạn bổ sung còn lại để `source_page = null` và được ghi trong hai cảnh báo theo văn bản. Đối với Nghị định 181, số trang dùng bản Công báo 899 + 900. Đối với Thông tư 69, số trang dùng bản Công báo 923 + 924. Số trang tính từ 1 trong tệp PDF.

## Bản đồ căn cứ nghiệm thu

Mười cặp mã đoạn và trang PDF của bản nền được giữ trong [acceptance_3_questions_v2.1-scrum58.md](acceptance_3_questions_v2.1-scrum58.md). Bảng dưới đây ghi phần căn cứ cần dùng khi nghiệm thu bản tích hợp. Mã rút gọn dùng tiền tố số hiệu văn bản ở cùng hàng.

| Câu | Căn cứ | Mã đoạn | Trang PDF bắt đầu |
| --- | --- | --- | --- |
| Q1 | Điểm a khoản 1 Điều 9, bản gốc Luật 48/2024/QH15 | `48/2024/QH15::D9::K1::Pa` | 8 |
| Q1 | Điều 4 Luật 90/2025/QH15 sửa điểm a khoản 1 Điều 9, bổ sung hàng hóa xuất khẩu tại chỗ từ 01/07/2025. [Công báo 907 + 908](https://congbao.chinhphu.vn/van-ban/luat-so-90-2025-qh15-45389.htm) | Tham chiếu trong `legal_metadata`, chưa có đoạn trong chỉ mục | 37 (trang in 40) |
| Q2 | Luật 48/2024/QH15, Điều 14 | `48/2024/QH15::D14` theo bảng v2.1 | 13–15 |
| Q2 | Nghị định 181/2025/NĐ-CP, Điều 25 về hóa đơn, chứng từ. [Công báo 899 + 900](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-181-2025-nd-cp-45379/57344.htm) | `181/2025/NĐ-CP::D25::K0::P0` | 35 |
| Q2 | Nghị định 181/2025/NĐ-CP, Điều 26 về chứng từ thanh toán và trường hợp đặc thù | `D26::K1::P0`, `D26::K2::Pa` | 35 |
| Q2 | Nghị định 181/2025/NĐ-CP, Điều 26 khoản 2, điểm b đến g trong bản nguồn | `D26::K2::Pb`, `Pc`, `Pd`, `Pđ`, `Pe`, `Pg` | 36 |
| Q2 | Nghị định 181/2025/NĐ-CP, Điều 26 khoản 2 điểm h, i và khoản 3 | `D26::K2::Ph`, `D26::K2::Pi`, `D26::K3::P0` | 37 |
| Q2 | Thông tư 69/2025/TT-BTC, chứng từ nộp thuế thay phía nước ngoài nếu có tình tiết tương ứng. [Công báo 923 + 924](https://congbao.chinhphu.vn/van-ban/thong-tu-so-69-2025-tt-btc-45440/57458.htm) | `69/2025/TT-BTC::D6::K0::P0` | 4 |
| Q2 | Thông tư 69/2025/TT-BTC, mốc hiệu lực và thay thế Thông tư 219 | `D10::K1::P0`, `D10::K2::Pa` | 13 |
| Q2 | Thông tư 69/2025/TT-BTC, bãi bỏ Điều 1 Thông tư 26 và trách nhiệm phản ánh vướng mắc | `D10::K3::Pe`, `D10::K4::P0` | 15 |
| Q3 | Khoản 1 và khoản 2 Điều 29 Luật 109/2025/QH15. [Văn bản gốc](https://vanban.chinhphu.vn/?pageid=27160&docid=216495) | `109/2025/QH15::D29::K1::P0`, `109/2025/QH15::D29::K2::P0` | 14, 15 |

## Mốc hiệu lực và giới hạn dữ liệu

- Hai nguồn của Thanh là bản gốc có hiệu lực từ 01/07/2025, phù hợp để tra cứu câu 2 ở kỳ 08/2025. Điều 25–26 của Nghị định 181 cung cấp căn cứ chính cho chứng từ và thanh toán. Điều 6 và Điều 10 của Thông tư 69 dùng cho phạm vi chứng từ nộp thay và hiệu lực tương ứng.
- Sổ nguồn ghi nhận Nghị định 359/2025/NĐ-CP có hiệu lực từ 01/01/2026, Nghị định 144/2026/NĐ-CP từ 20/06/2026, và Nghị định 421/2026/NĐ-CP thay thế Phụ lục II từ 26/11/2026. Đây là quan hệ có dẫn nguồn trong `legal_metadata`. Nội dung của ba văn bản sửa đổi chưa có trong chỉ mục v2.2. Không gán ngày hết hiệu lực toàn văn cho Nghị định 181 hoặc Thông tư 69 khi chưa có căn cứ. [359/2025/NĐ-CP](https://vanban.chinhphu.vn/?docid=216388&pageid=27160&typegroupid=4) · [144/2026/NĐ-CP](https://vanban.chinhphu.vn/?docid=218020&pageid=27160) · [421/2026/NĐ-CP](https://vanban.chinhphu.vn/?docid=220382&pageid=27160)
- Q3 giữ riêng ngày hiệu lực chung 01/07/2026 và kỳ áp dụng năm 2026 cho thu nhập từ kinh doanh, tiền lương, tiền công của cá nhân cư trú. Bản dữ liệu ghi phạm vi ngoại lệ trong `legal_metadata["109/2025/QH15"].applicability`; cần kiểm tra bộ lọc của backend sử dụng được trường này. [Giải đáp trên Cổng Chính phủ](https://chinhsachonline.chinhphu.vn/tu-2026-tien-luong-tien-cong-tinh-thue-thu-nhap-ca-nhan-theo-quy-dinh-nao-84703.htm)

## Kiểm thử với Luân

Kiểm tra cục bộ đạt 50/50 bài test pipeline. Hàm chuyển đổi snapshot và schema Pydantic của backend tại commit `046f9b3` xác thực đủ 12 văn bản và 2.028 đoạn. Dịch vụ nạp của bản backend đó đã ghi đủ dữ liệu vào SQLite cô lập, giữ đúng trang bắt đầu của Điều 26 Nghị định 181 và giữ 335 trang chưa ánh xạ ở trạng thái `null`. Tạo lại snapshot, báo cáo và tệp cảnh báo trong thư mục tạm cho kết quả trùng SHA-256.

1. Dùng cơ sở dữ liệu PostgreSQL thử nghiệm riêng đã áp dụng migration của backend. Nếu đang dùng nhánh backend có hỗ trợ import snapshot, đứng trong `backend/` và chạy `python -m scripts.import_legal_document --input ../data_pipeline/local_data/snapshots/snapshot_v2.2.json --as-of 2026-12-24`. Dùng tài khoản và cấu hình của môi trường thử nghiệm.
2. Đối chiếu 12 văn bản và 2.028 đoạn. Kiểm tra trực tiếp trang 35–37 của Điều 25–26 Nghị định 181 và trang 13, 15 của Điều 10 Thông tư 69 trong bản PDF đã nêu. Các trang chưa xác minh phải vẫn là `null`.
3. Qua API, Q1 cần chỉ ra bản sửa đổi hoặc báo thiếu đoạn nếu backend chỉ đọc chỉ mục. Q2 ở kỳ 08/2025 cần trả đúng Điều 25–26 của bản 181 gốc theo tình tiết và không đưa các sửa đổi từ 2026 vào câu trả lời. Q3 cần phân biệt ngày hiệu lực chung với kỳ áp dụng khi hỏi về tiền lương của cá nhân cư trú năm 2026, kể cả khi ngày tra cứu nằm trước 01/07/2026.
4. Importer được xem trong nhánh backend chỉ chuyển danh sách `documents` vào PostgreSQL. Cần xác nhận riêng cách lưu và sử dụng `legal_metadata` trước khi kết luận các quan hệ và ngoại lệ có tác dụng trong API. Lượt này terminal chưa kết nối được Docker Engine và cổng PostgreSQL cục bộ không mở.

Từ thư mục gốc repo, có thể tái tạo bản cục bộ bằng `python -m data_pipeline.registry.build_integrated_snapshot`.
