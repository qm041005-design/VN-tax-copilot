# Bàn giao thử Legal Registry v2.3

[snapshot_v2.3.json](snapshot_v2.3.json) · [checksums_v2.3.txt](checksums_v2.3.txt) · [coverage_v2.3.md](coverage_v2.3.md) · [page_mapping_v2.3.csv](page_mapping_v2.3.csv) · [source_register_v2.3.json](source_register_v2.3.json) · [issues_v2.3.json](issues_v2.3.json)

## Dữ liệu và phạm vi

- Nền `v2.2` tại commit `846b820` giữ nguyên 2.028 mã đoạn và nội dung. Cập nhật cơ quan ban hành, nguồn PDF và trang ở các trường riêng.
- Gói SCRUM-66 gồm 156 bản ghi OCR theo trang và hàng đợi đối chiếu của Quy từ commit `d427293cab6735e5e84cff21190cbe5ddb8413c8`. Kiểm tra mã băm của tệp bàn giao, liên kết mỗi dòng hàng đợi với đúng mã băm PDF và giữ nguyên các tệp OCR nhận được. [Hồ sơ của Quy](https://github.com/qm041005-design/VN-tax-copilot/blob/d427293/data_pipeline/evidence/scrum66_ocr_verification_v1.md)
- Nhận thêm bàn giao SCRUM-75 từ commit `1b7c4c563e78b33de35198b9851adf5db5592fcb`. Đã kiểm tra SHA-256 của PDF ký Luật 108, Luật 149 và văn bản hợp nhất 112 khớp sổ bàn giao. Đã tìm được hồ sơ và PDF ký của Luật 09, kiểm tra cả hai trang và lưu bản chép có mã băm PDF. [Hồ sơ Luật 09](https://vanban.chinhphu.vn/?docid=218095&pageid=27160)
- Snapshot có 16 văn bản, 796 trang PDF nguồn và 2.219 đoạn. Có 2.028 đoạn từ nền, 67 đoạn của 10 điều cấp cao Luật 90 và 124 đoạn thuộc Luật 108, 149 và 09. Phần mở đầu nằm ở `preamble`. Các điều trích dẫn trong phần sửa đổi nằm trong điều cấp cao tương ứng.
- Điền đủ 352 trang bắt đầu cho đoạn thuộc Nghị định 181 và Thông tư 69 trên **bản PDF có chữ ký của Quy**. Có 347 kết quả đối chiếu tự động và 5 điểm được kiểm tra trực tiếp trên ảnh trang PDF. Phương pháp theo từng mã đoạn nằm ở `legal_metadata[doc_code].source_review.page_mapping`. Số trang của bản Công báo trong mapping v2.2 thuộc một ấn bản khác.
- Đối chiếu đủ 335/335 dòng từ hàng đợi SCRUM-75 với mã đoạn chuẩn của v2.2. Có 276 mã đầu vào cần sửa dạng ký tự lỗi khi đối chiếu. CSV giữ mã đoạn chuẩn và đánh dấu các dòng thuộc hàng đợi.
- Bổ sung quan hệ Luật 108 với Luật Quản lý thuế 38/2019/QH14, lưu ngoại lệ và chuyển tiếp tại Điều 52–53. Liên kết các điều sửa đổi của Luật 149 và Luật 09 với đoạn trong snapshot, bổ sung quan hệ Luật 09 với Luật Thuế TTĐB. Giữ riêng ngày hiệu lực chung của Luật 09 và ngày áp dụng Điều 1–3. Các văn bản thay đổi Nghị định 181 từ năm 2026 vẫn là quan hệ tham chiếu cho Q2 kỳ 08/2025.

## Ba câu nghiệm thu

| Câu | Căn cứ trong bản v2.3 | Trang PDF |
| --- | --- | ---: |
| Q1 | Điểm a khoản 1 Điều 9 Luật 48 bản gốc giữ `48/2024/QH15::D9::K1::Pa`. Phần sửa đổi có mã `90/2025/QH15::D4::K0::P0`. | Luật 48 trang 8. Đoạn Luật 90 trải từ 32–33, quy định về xuất khẩu tại chỗ ở trang 33. [PDF ký Luật 90](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/7/90qh.signed.pdf) |
| Q2 | Giữ các mã Điều 14 Luật 48 đã đối chiếu. Nghị định 181 giữ `181/2025/NĐ-CP::D25::K0::P0` và các mã Điều 26. [PDF ký Nghị định 181](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/7/181nd.signed.pdf) | 13–15 cho Luật 48; 32–34 cho Điều 25–26 Nghị định 181 |
| Q2 | Thông tư 69 giữ `69/2025/TT-BTC::D6::K0::P0`, `69/2025/TT-BTC::D10::K2::Pa` và `69/2025/TT-BTC::D10::K3::Pe`. [PDF ký Thông tư 69](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/7/69-btc.signed.pdf) | Lần lượt 4, 10, 12 |
| Q3 | Giữ `109/2025/QH15::D29::K1::P0` và `109/2025/QH15::D29::K2::P0`. Metadata giữ riêng ngày hiệu lực chung và ngoại lệ kỳ tính thuế 2026. | 14–15 |

## Sổ nguồn và hạn chế còn mở

- Sổ nguồn có 19 mục gồm 16 văn bản trong chỉ mục, hai văn bản hợp nhất và một bài hỏi đáp. Có cơ quan trả lời và phạm vi tình huống cho bài 84703. Văn bản hợp nhất 112 ghi rõ hai luật cấu thành và giới hạn dùng làm nguồn tham khảo.
- HTML 84703 trong Git có mã băm khác sổ SCRUM-75. Sổ nguồn lưu hai giá trị để đối soát và chỉ dùng đường dẫn và metadata của bài. Công văn và danh sách nguồn bắt buộc bổ sung còn chờ nhóm xác nhận. Quyền dùng cho môi trường doanh nghiệp và trạng thái duyệt chuyên gia vẫn đang chờ.
- Hàng đợi SCRUM-66 có 109 cờ OCR, còn SCRUM-75 ghi 6 trang có cờ tại Luật 108, Luật 149 và văn bản hợp nhất 112. Quy đã đối chiếu ảnh một số trang, các cờ OCR vẫn được giữ để theo dõi. Số lỗi cấu trúc bằng 0.

## Cách tái tạo và kiểm thử

```powershell
.\.venv\Scripts\python.exe -B -m data_pipeline.registry.build_snapshot_v23 --output-dir $env:TEMP\vntax-v23
.\.venv\Scripts\python.exe -B -m pytest -q --basetemp "data_pipeline/local_data/test-v23-$([guid]::NewGuid().ToString('N'))" data_pipeline/tests
```

- **Luân:** Nạp snapshot vào PostgreSQL thử nghiệm có migration. Đối chiếu 16 văn bản và 2.219 đoạn, kiểm tra điều khoản và trang nguồn từng câu. Đối chiếu chính sách hiệu lực theo đoạn với trường ngoại lệ theo phạm vi và quan hệ trong metadata.
- **Thanh và An:** Chạy lại truy xuất và trích dẫn trên chính checksum của bản v2.3. Q1 phải truy xuất đoạn Luật 90 đã lập chỉ mục, Q2 giữ đúng kỳ 08/2025, Q3 phân biệt ngày hiệu lực chung với kỳ tính thuế.
- **Đan:** Đối chiếu kết quả nghiệm thu với bảng trên, ghi lại tài liệu còn thiếu và cập nhật phạm vi bản phát hành khi nhóm xác nhận danh sách bắt buộc.

Kiểm thử pipeline cục bộ 53/53 đạt. Tạo lại 5 tệp khớp SHA-256. Dịch vụ nạp backend tại `a89ad0e` ghi đủ 16 văn bản, 2.219 đoạn và 2 ngoại lệ `first_tax_year` trên SQLite cô lập, đồng thời giữ đúng ngày áp dụng theo đoạn của Luật 09. Quy tắc chuyển tiếp chỉ cho năm 2025 của Thông tư 96 vẫn nằm trong snapshot vì API nạp hiện chỉ nhận ngoại lệ từ một năm trở đi. Luân cần đối chiếu quy tắc này và quan hệ văn bản qua PostgreSQL/API của nhóm.
