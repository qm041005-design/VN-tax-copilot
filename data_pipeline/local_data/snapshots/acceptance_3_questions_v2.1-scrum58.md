# Bản bàn giao tích hợp Legal Registry v2.1-scrum58

Snapshot dùng 10 JSON OCR của Quy từ commit `c2842f2a170a27d74dcf22abca8fb0a9969fae6b` trên `origin/feature/04-data-ocr-ingestion` lưu cục bộ. Đã đối chiếu byte của cả 18 tệp OCR và hồ sơ rà soát được đồng bộ. Kết quả rà ngày hiệu lực, phạm vi và quan hệ của từng văn bản nằm trong [LEGAL_REGISTRY_REVIEW.md](../../../docs/LEGAL_REGISTRY_REVIEW.md).

- File dùng để tích hợp nội bộ là [snapshot_v2.1-scrum58.json](snapshot_v2.1-scrum58.json), SHA-256 `d100c788d2360059c30ff7a8e2ccfe31c387e796ce8cafd352603bdaf8b12c6e`.
- Nạp strict trên SQLite thành công với 10 văn bản, 571 trang OCR liên tục và có nội dung, 1.676 đoạn, 0 văn bản lỗi và 0 cảnh báo đoạn. Có 4 ngày hết hiệu lực toàn văn, 13 quan hệ và 3 ghi nhận về kỳ áp dụng hoặc chuyển tiếp. [coverage_v2.1-scrum58.md](coverage_v2.1-scrum58.md) · [issues_v2.1-scrum58.json](issues_v2.1-scrum58.json)
- So với `v2.0-scrum49`, cả 1.676 mã đoạn và trang nguồn đều khớp. Nội dung 40 đoạn thay đổi sau đồng bộ OCR và lọc đầu trang Công báo. Bản OCR gốc của Quy được giữ nguyên.
- Hồ sơ SCRUM-58 ghi nhận 52/571 trang duy nhất đã rà riêng. Đợt đối chiếu tự động trên 519 trang còn lại có 514 trang khớp và 5 trang khác do đã sửa OCR sau lần trích xuất thứ hai. 519 trang vẫn chờ rà thủ công theo hồ sơ của Quy. [scrum58_ocr_verification_v1.md](../../evidence/scrum58_ocr_verification_v1.md)

## Bản đồ căn cứ trong snapshot

Đã khớp cả 10 cặp `stable_id` và trang PDF với hàng đợi kiểm chứng của Quy. Trang là chỉ số PDF tính từ 1, theo đúng bản nguồn ghi trong từng hàng. [scrum58_review_queue_v1.csv](../../evidence/scrum58_review_queue_v1.csv)

| Câu | Phạm vi căn cứ | Mã đoạn trong snapshot | Trang PDF |
| --- | --- | --- | ---: |
| Q1 | Điều 9 khoản 1 điểm a, bản gốc Luật 48/2024/QH15 | `48/2024/QH15::D9::K1::Pa` | 8 |
| Q2 | Nguyên tắc khấu trừ | `48/2024/QH15::D14::K1::Pa` | 13 |
| Q2 | Sử dụng đồng thời cho hoạt động chịu thuế và không chịu thuế | `48/2024/QH15::D14::K1::Pb` | 13 |
| Q2 | Kỳ kê khai khấu trừ | `48/2024/QH15::D14::K1::Pđ` | 14 |
| Q2 | Hóa đơn và chứng từ nộp thuế | `48/2024/QH15::D14::K2::Pa` | 15 |
| Q2 | Thanh toán không dùng tiền mặt | `48/2024/QH15::D14::K2::Pb` | 15 |
| Q2 | Trường hợp không được khấu trừ | `48/2024/QH15::D14::K3::P0` | 15 |
| Q2 | Thẩm quyền quy định chi tiết | `48/2024/QH15::D14::K4::P0` | 15 |
| Q3 | Ngày hiệu lực chung | `109/2025/QH15::D29::K1::P0` | 14 |
| Q3 | Kỳ tính thuế 2026 cho nhóm thu nhập được quy định tại khoản 2 | `109/2025/QH15::D29::K2::P0` | 15 |

## Nguồn cần bổ sung hoặc kiểm chứng khi nghiệm thu

| Câu | Nguồn và phạm vi cần dùng | Trạng thái |
| --- | --- | --- |
| Q1 | Điều 4 [Luật 90/2025/QH15](https://vanban.chinhphu.vn/?docid=214558&pageid=27160&typegroupid=3) sửa điểm a khoản 1 Điều 9 từ 01/07/2025, bổ sung hàng hóa xuất khẩu tại chỗ. Có thể đối chiếu tại [93/VBHN-VPQH, PDF trang 9](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/8/93-vbhn-vpqh1.pdf#page=9). | Đã ghi quan hệ sửa đổi. Phần sửa đổi chưa có đoạn OCR hoặc `stable_id` trong snapshot. Đoạn bản gốc chỉ dùng khi câu hỏi hỏi riêng văn bản gốc. |
| Q2 | Điều 25–26 [Nghị định 181/2025/NĐ-CP](https://vanban.chinhphu.vn/?docid=214336&pageid=27160) cho hồ sơ hóa đơn và thanh toán tại kỳ 08/2025. Điều 10 [Thông tư 69/2025/TT-BTC](https://vanban.chinhphu.vn/?docid=214417&pageid=27160) làm căn cứ kiểm tra thay thế Thông tư 219 và bãi bỏ Điều 1 Thông tư 26. | Hai văn bản chưa có trong gói OCR. Dữ kiện doanh nghiệp còn cần làm rõ gồm giá trị giao dịch, phương thức thanh toán, hóa đơn hoặc chứng từ và mục đích sử dụng đầu vào. |
| Q3 | Khoản 1–2 Điều 29 Luật 109/2025/QH15 đủ cho phạm vi câu hỏi hiện tại. Dùng [112/VBHN-VPQH](https://vanban.chinhphu.vn/?docid=218215&pageid=27160) để đối chiếu khi câu hỏi mở rộng sang phần sửa đổi. | Đã khớp cả hai đoạn và đã kiểm tra câu OCR về kỳ tính thuế 2026. Cần kiểm tra backend chọn được căn cứ theo kỳ tính thuế. |

## Phạm vi bàn giao

48 bài kiểm thử pipeline đã qua. Bản này phục vụ tích hợp nội bộ. PostgreSQL chưa được chạy thử vì terminal không kết nối được Docker Engine và cổng PostgreSQL cục bộ không mở. Importer backend cần hỗ trợ lưu và sử dụng `legal_metadata` để áp dụng quan hệ và ngoại lệ theo kỳ khi tra cứu. Các nguồn còn thiếu và thẩm định quyền sử dụng vẫn là phần cần hoàn tất trước khi nghiệm thu đầy đủ hoặc triển khai sản xuất.
