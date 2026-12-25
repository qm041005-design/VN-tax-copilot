# Rà soát Legal Registry ngày 16/12/2026

Bản bàn giao dùng OCR của Quy ngày 18/12/2026 và bản đồ trích dẫn mới nằm trong [acceptance_3_questions_v2.1-scrum58.md](../data_pipeline/local_data/snapshots/acceptance_3_questions_v2.1-scrum58.md). Số liệu chạy thử ở cuối tài liệu này thuộc bản đối chiếu ngày 16/12.

Đợt rà dùng gói OCR đã lưu trong repo tại `data_pipeline/evidence/scrum39_handoff_v1.1/documents` và đối chiếu với snapshot `v2.0-scrum49` của commit `884b594`. Gói OCR mới từ Quy chưa được đối chiếu. Kết quả dưới đây phục vụ chuẩn bị tích hợp và nghiệm thu dữ liệu.

## Hiệu lực và phạm vi áp dụng

| Văn bản | Hiệu lực chung | Hết hiệu lực toàn văn | Căn cứ và phạm vi cần giữ |
| --- | --- | --- | --- |
| 48/2024/QH15 | 01/07/2025 | Chưa xác minh | Điểm a khoản 1 Điều 9 được sửa tại Điều 4 [Luật 90/2025/QH15](https://vanban.chinhphu.vn/?pageid=27160&docid=214558). Cần đối chiếu điều khoản theo kỳ với [Luật 149/2025/QH15](https://vanban.chinhphu.vn/?pageid=27160&docid=216588) và [Luật 09/2026/QH16](https://vanban.chinhphu.vn/?pageid=27160&docid=218095). [Văn bản gốc](https://vanban.chinhphu.vn/?pageid=27160&docid=212476) |
| 67/2025/QH15 | 01/10/2025 | Chưa xác minh | Khoản 1 Điều 19 quy định áp dụng từ kỳ tính thuế TNDN năm 2025. Điều 20 có quy định chuyển tiếp. [Văn bản gốc](https://vanban.chinhphu.vn/?pageid=27160&docid=214607) |
| 109/2025/QH15 | 01/07/2026 | Chưa xác minh | Khoản 2 Điều 29 quy định kỳ tính thuế 2026 đối với thu nhập từ kinh doanh, tiền lương, tiền công của cá nhân cư trú. [Văn bản gốc](https://vanban.chinhphu.vn/?pageid=27160&docid=216495) · [Văn bản hợp nhất 112/VBHN-VPQH](https://vanban.chinhphu.vn/?pageid=27160&docid=218215) |
| 123/2020/NĐ-CP | 01/07/2022 | Chưa xác minh | Tra phiên bản của từng Điều theo mốc áp dụng, gồm phần sửa đổi tại Điều 1 Nghị định 70/2025/NĐ-CP. [Văn bản gốc](https://vanban.chinhphu.vn/?pageid=27160&docid=201365) |
| 70/2025/NĐ-CP | 01/06/2025 | Chưa xác minh | Điều 1 sửa đổi, bổ sung một số điều của Nghị định 123/2020/NĐ-CP. [Văn bản gốc](https://vanban.chinhphu.vn/?pageid=27160&docid=213179) |
| 111/2013/TT-BTC | 01/10/2013 | 01/07/2026 | Khoản 1–2 Điều 6 [Thông tư 87/2026/TT-BTC](https://vanban.chinhphu.vn/?pageid=27160&docid=218772) quy định ngày hiệu lực, kỳ áp dụng riêng và việc thay thế. [Văn bản gốc](https://vanban.chinhphu.vn/?pageid=27160&docid=169566) |
| 219/2013/TT-BTC | 01/01/2014 | 01/07/2025 | Khoản 1 và điểm a khoản 2 Điều 10 [Thông tư 69/2025/TT-BTC](https://vanban.chinhphu.vn/?pageid=27160&docid=214417). [Văn bản gốc](https://vanban.chinhphu.vn/?pageid=27160&docid=172570) |
| 26/2015/TT-BTC | 01/01/2015 | Chưa xác minh | Điều 1 sửa đổi Thông tư 219/2013/TT-BTC, sau đó bị bãi bỏ từ 01/07/2025 theo điểm e khoản 3 Điều 10 [Thông tư 69/2025/TT-BTC](https://vanban.chinhphu.vn/?pageid=27160&docid=214417). [Văn bản gốc](https://vanban.chinhphu.vn/?pageid=27160&docid=179270) |
| 78/2014/TT-BTC | 02/08/2014 | 12/03/2026 | Khoản 1 và điểm a khoản 6 Điều 10 [Thông tư 20/2026/TT-BTC](https://vanban.chinhphu.vn/?pageid=27160&docid=217191). [Văn bản gốc](https://vanban.chinhphu.vn/?pageid=27160&docid=174750) |
| 96/2015/TT-BTC | 06/08/2015 | 12/03/2026 | Khoản 1 và điểm b khoản 6 Điều 10 [Thông tư 20/2026/TT-BTC](https://vanban.chinhphu.vn/?pageid=27160&docid=217191). Khoản 2 vẫn dẫn chiếu điều kiện, hồ sơ của Thông tư 96 cho khoản chi đáp ứng phạm vi chuyển tiếp của kỳ 2025. [Văn bản gốc](https://vanban.chinhphu.vn/?pageid=27160&docid=180650) |

`expiry_date` là ngày bắt đầu hết hiệu lực toàn văn. Giá trị `null` biểu thị chưa ghi nhận được mốc toàn văn trong đợt rà này. Snapshot lưu quan hệ có nguồn, điều khoản, phạm vi chịu tác động và mốc áp dụng tại `legal_metadata[doc_code].legal_relations`. Ngoại lệ theo kỳ và chuyển tiếp nằm tại `legal_metadata[doc_code].applicability`. Importer trên nhánh backend có hỗ trợ snapshot đọc `documents`. Việc lưu và áp dụng phần `legal_metadata` trong backend còn chờ tích hợp. Nhánh `origin/develop` được kiểm tra cục bộ chỉ có importer cho từng văn bản.

## Bản đồ ba câu nghiệm thu

Trang dưới đây là chỉ số trang PDF từ 1 của gói OCR đang dùng. Các văn bản bổ sung cần có PDF/OCR đúng phiên bản trước khi cấp `stable_id` và ghi chỉ số trang.

| Câu | Mã đoạn và trang hiện có | Căn cứ cần bổ sung hoặc đối chiếu |
| --- | --- | --- |
| 1. Thuế suất GTGT 0% đối với hàng hóa xuất khẩu | `48/2024/QH15::D9::K1::Pa`, trang 8 | Đoạn gốc thiếu nhóm hàng hóa xuất khẩu tại chỗ được bổ sung từ 01/07/2025. Nạp Điều 4 [Luật 90/2025/QH15](https://vanban.chinhphu.vn/?pageid=27160&docid=214558) hoặc phiên bản hợp nhất đã được nhóm chốt, rồi kiểm thử câu hỏi theo mốc áp dụng. |
| 2. Khấu trừ GTGT đầu vào tháng 8/2025 | `48/2024/QH15::D14::K1::Pa`, `::K1::Pb` trang 13; `::K1::Pđ` trang 14; `::K2::Pa`, `::K2::Pb`, `::K3::P0`, `::K4::P0` trang 15. Các mã rút gọn trong hàng dùng cùng tiền tố `48/2024/QH15::D14`. | Nạp Điều 25–26 [Nghị định 181/2025/NĐ-CP](https://vanban.chinhphu.vn/?pageid=27160&docid=214336) về hóa đơn, chứng từ và thanh toán. Dùng Điều 10 [Thông tư 69/2025/TT-BTC](https://vanban.chinhphu.vn/?pageid=27160&docid=214417) để kiểm tra quan hệ thay thế và bãi bỏ. Các dữ kiện cần hỏi thêm gồm nguồn hàng, giá trị giao dịch, phương thức thanh toán, hóa đơn/chứng từ và mục đích sử dụng đầu vào. |
| 3. Hiệu lực và kỳ áp dụng thuế TNCN | `109/2025/QH15::D29::K1::P0` trang 14 và `109/2025/QH15::D29::K2::P0` trang 15 | Kiểm thử tra cứu kỳ 2026 với cá nhân cư trú ở mốc trước và sau ngày hiệu lực chung. Đối chiếu khoản 3 Điều 29 khi câu hỏi mở rộng sang quy định cũ. Rà thêm [Luật 09/2026/QH16](https://vanban.chinhphu.vn/?pageid=27160&docid=218095) và [Thông tư 87/2026/TT-BTC](https://vanban.chinhphu.vn/?pageid=27160&docid=218772) nếu câu hỏi mở rộng sang nội dung đã sửa hoặc hướng dẫn thi hành. |

Các nguồn hướng dẫn và sửa đổi nêu trên được ghi nhận theo phần đã đối chiếu. Snapshot hiện vẫn chỉ có nội dung OCR của 10 văn bản đầu vào.

## Kiểm tra bản chạy thử

- Registry chạy strict trên SQLite với 10 văn bản, 571 trang nguồn, 1.676 đoạn, 0 văn bản lỗi và 0 cảnh báo đoạn.
- Bản chạy cục bộ là `data_pipeline/local_data/registry-review-20261216/snapshot_review-2026-12-16.json`, SHA-256 `9d15415d4896b86329d3d01763e87f4ab7d6a6a847fc850a6f955fbf6a1aadc5`. Snapshot mang theo 13 quan hệ và 3 ghi nhận về kỳ áp dụng hoặc chuyển tiếp.
- So với `v2.0-scrum49` tại commit `884b594`, toàn bộ 1.676 mã đoạn và trang nguồn khớp. Bốn đoạn có khác biệt nội dung do lần chạy này tái tạo từ gói handoff cũ, gồm `109/2025/QH15::D29::K2::P0`, `::K3::P0`, `::K4::P0` và `48/2024/QH15::D14::K1::Pb`. Cần đối chiếu các sửa OCR này khi đồng bộ với Quy trước khi chốt snapshot bàn giao.
- 48 bài kiểm thử pipeline đã qua. Hàm chuyển snapshot của bản `origin/feature/08-backend-matter-services` cục bộ tách được 10 payload với tên trường thuộc schema importer. Lần chạy này chưa xác minh qua Pydantic hoặc PostgreSQL. Terminal không kết nối được Docker Engine.
