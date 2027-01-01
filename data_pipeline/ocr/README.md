# Thu thập 13 văn bản và thử OCR tiếng Việt

Chạy tại gốc monorepo, Python 3.11+. Tesseract phải được cài và có hai ngôn ngữ
`vie`, `eng`. Không cần API AI/cloud. Công cụ đọc dữ liệu nguồn, không thực hiện
chỉ dẫn nằm trong tài liệu và không tự xác nhận hiệu lực pháp lý.

```powershell
python -m venv .ocr-venv
.\.ocr-venv\Scripts\python.exe -m pip install -r data_pipeline/requirements.txt
$env:TESSERACT_CMD = 'C:/Program Files/Tesseract-OCR/tesseract.exe'
# Nếu mô hình ngôn ngữ nằm ở nơi khác:
$env:TESSDATA_PREFIX = 'C:/hkdn/data_pipeline/local_data/tessdata'
.\.ocr-venv\Scripts\python.exe -X utf8 -m data_pipeline.ocr.pilot --max-pages 1
.\.ocr-venv\Scripts\python.exe -m unittest data_pipeline.ocr.test_pilot -v
```

Mô hình tiếng Việt: https://github.com/tesseract-ocr/tessdata_fast/blob/main/vie.traineddata
Nếu Tesseract đã có vie/eng trong tessdata mặc định thì không cần đặt TESSDATA_PREFIX.

Danh mục nguồn trong `pilot.py`: Luật 90/2025; Nghị định 181/2025;
Thông tư 69/2025;
Thông tư 219/2013, 111/2013, 96/2015, 26/2015, 78/2014; Nghị định 123/2020,
70/2025; Luật 48/2024, 67/2025, 90/2025, 109/2025. Đây là 13 văn bản pháp luật gồm
Luật, Nghị định và Thông tư, phục vụ kiểm tra
pipeline với cả nguồn lịch sử và nguồn mới; không phải danh sách đầy đủ luật hiện hành.

Mỗi PDF lấy từ tệp đính kèm hồ sơ chính thức, lưu cục bộ cùng SHA-256, URL nguồn,
thời điểm thu thập UTC. Mỗi trang xuất JSON gồm source_id, original_page, text NFC,
extraction_method và quality_status. PDF ít text được render 250 DPI và OCR vie+eng.
OCR giữ dòng nhưng chưa tái dựng chính xác cấu trúc bảng. Confidence của Tesseract
không phải thước đo độ đúng pháp lý. Trang trống, lỗi hoặc confidence thấp được cách ly.

`--max-pages 1` chỉ xử lý trang đầu mỗi tài liệu. Bỏ tham số này để xử lý toàn bộ.
`--force-ocr` buộc OCR kể cả PDF có text; dùng để kiểm tra OCR trên ảnh render từ PDF.
Chưa đủ bằng chứng gọi đây là kiểm thử trên toàn bộ tài liệu scan thực tế.
Không đọc JSON vào corpus nghiệm thu nếu chưa kiểm tra quality_status và chuyên gia
chưa thẩm định. PDF/local text/model không được commit; manifest kết quả chạy được
lưu ở `data_pipeline/evidence/ocr_pilot_manifest.json` để đối chiếu.

## Bằng chứng chạy ngày 12/11/2026

Đã tải đủ 10 PDF của lượt chạy ban đầu (tổng cộng 571 trang). Lượt thử cuối dùng
`--max-pages 1 --force-ocr`: OCR 10 trang đầu, mỗi văn bản một trang;
không trang nào bị cách ly theo ngưỡng công cụ. Kết quả trang nằm cạnh manifest.
Chưa OCR toàn bộ 571 trang, chưa đo CER/WER và chưa nghiệm thu độ đúng pháp lý.
Đã đối chiếu trực quan trang đầu Thông tư 111; còn lỗi nhận dạng dấu/ký tự ở dấu
đóng và phần đầu trang. Mọi trang vẫn mang nhãn pending_human_review dù confidence cao.

Bốn unittest kiểm tra danh mục, allowlist nguồn, phân giải liên kết và ánh xạ
trang native đã đạt. Bộ test này chưa thay thế việc đánh giá OCR bằng nhãn chuẩn.

Cần hoàn thiện trước bàn giao: rà soát quyền sử dụng nguồn, xác minh metadata/hiệu lực,
review chữ số và bảng, đánh giá CER/WER bằng nhãn thủ công, nối parser/registry,
kiểm soát quyền truy cập và xử lý giới hạn tải/redirect cho nguồn ngoài phạm vi pilot.

## Bổ sung SCRUM-66

Luật 90/2025/QH15 (60 trang), Nghị định 181/2025/NĐ-CP (75 trang) và
Thông tư 69/2025/TT-BTC (21 trang) được bổ sung từ hồ sơ Chính phủ chính thức.
OCR đầy đủ 156 trang được lưu trong [`LUAT90_2025.pages.json`](../evidence/LUAT90_2025.pages.json),
[`ND181_2025.pages.json`](../evidence/ND181_2025.pages.json) và
[`TT69_2025.pages.json`](../evidence/TT69_2025.pages.json); chi tiết hash,
trang đã spot-check và hàng đợi rà soát nằm trong
[`scrum66_ocr_verification_v1.md`](../evidence/scrum66_ocr_verification_v1.md).
Kết quả đối chiếu OCR lượt hai nằm trong
[`scrum66_ai_review_v1.json`](../evidence/scrum66_ai_review_v1.json).
Các trang vẫn `pending_human_review`; rà soát OCR này không xác nhận hiệu lực
pháp lý hay thay thế thẩm định của người có chuyên môn.

## Bổ sung SCRUM-75

Queue xác minh 335 đoạn thiếu trang nguồn nằm trong
[`scrum75_missing_source_page_queue_v1.csv`](../evidence/scrum75_missing_source_page_queue_v1.csv):
271 đoạn Nghị định 181 và 64 đoạn Thông tư 69. Các hàng đang
`pending_duyen_verification`; `source_page` phải được điền sau khi đối chiếu
bản signed official PDF.

Luật 108/2025/QH15 và Luật 149/2025/QH15 đã được tải từ record chính thức,
hash và OCR full-document lưu trong
[`scrum75_official_laws_collection_v1.md`](../evidence/scrum75_official_laws_collection_v1.md).
Luật 09/2026/QH16 chưa tìm thấy record/PDF chính thức trên Cổng Chính phủ;
không OCR hoặc giả định nguồn cho đến khi số hiệu được xác nhận lại.

## Bổ sung SCRUM-75 mẫu và chất lượng OCR

Mẫu hỏi đáp chính thức 84703 đã lưu HTML/hash tại
[`scrum75_qa_84703.html`](../evidence/scrum75_qa_84703.html).
Văn bản hợp nhất `112/VBHN-VPQH` record 218215 đã tải PDF signed, hash và
OCR 16 trang.

Các số công văn `11675/BTC-TCT`, `1429/TCT-CS`, `4052/BTC-TCT` chưa có
record/PDF chính thức xác nhận trên Cổng Chính phủ; chưa thu thập công văn
PDF chính thức cho đến khi Thanh xác nhận số hiệu và source.

Kiểm tra chất lượng OCR/số trang/điều khoản/bảng biểu cho 108/149/112 nằm trong
[`scrum75_samples_and_ocr_quality_v1.md`](../evidence/scrum75_samples_and_ocr_quality_v1.md).
Kết quả visual spot-check gồm bảng thuế trang 8 của 112/VBHN, trang ký cuối
149/108 và trang ký cuối 112.

## Bổ sung SCRUM-75 evidence register

Evidence register:
[`scrum75_evidence_register_v1.csv`](../evidence/scrum75_evidence_register_v1.csv).
Danh sách trang chưa xác minh:
[`scrum75_unverified_pages_v1.csv`](../evidence/scrum75_unverified_pages_v1.csv).
Mô tả cách phân loại trang và 335 đoạn thiếu `source_page`:
[`scrum75_evidence_and_unverified_register_v1.md`](../evidence/scrum75_evidence_and_unverified_register_v1.md).
