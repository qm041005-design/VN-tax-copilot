# SCRUM-59 — kết quả truy hồi PostgreSQL

## Mốc chạy và dữ liệu

- Commit mã được đo: `2f13efe` (`fix(SCRUM-59): preserve source search default`).
- Thời điểm truy hồi: `2026-12-15 17:12:06–17:13:12` (Asia/Bangkok).
- Phiên bản dữ liệu: `v2.0-scrum49+supplement-scrum59-v1`.
- Snapshot gốc vẫn đủ 1.676 đoạn; importer chỉ bổ sung 378 đoạn của hai văn bản mới, tổng DB là 12 văn bản/2.054 đoạn.
- PostgreSQL được đo là service `db` của Docker Compose tại workspace. Không thay thế hay ghi đè 10 văn bản/1.676 đoạn gốc.
- Hai lần kiểm tra importer cho kết quả idempotent: lần đầu thêm 283 + 95 đoạn; lần sau nhận diện đúng dữ liệu hiện có và bỏ qua cả hai văn bản.

Nguồn chuẩn và SHA-256 của tệp gốc/chuẩn hóa được lưu trong [manifest.json](../../../data_pipeline/supplemental_sources/scrum59/manifest.json). Văn bản được xuất từ bản DOC trên Công báo Chính phủ: [Nghị định 181/2025/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-181-2025-nd-cp-45379/57344.htm) và [Thông tư 69/2025/TT-BTC](https://congbao.chinhphu.vn/van-ban/thong-tu-so-69-2025-tt-btc-45440/57458.htm). Số trang không được giữ tin cậy khi xuất DOC nên `source_page` để trống.

## Cách đo

- Chạy 29 câu từ bộ nghiệm thu/pilot SCRUM-50: 27 câu có 38 nhóm căn cứ mong đợi để tính recall; hai ca còn lại kiểm tra bộ lọc kỳ thuế/ngày nghiên cứu nhưng chưa có ID vàng nên không tính vào recall.
- Với Top-5, Top-10 và giới hạn tự chọn, API được gọi ba lượt đo cho mỗi câu, sau một lượt làm nóng. Mỗi cấu hình có 87 mẫu thời gian truy hồi.
- Đếm token cho hai bước sàng lọc và tạo bản nháp bằng cùng chỉ dẫn, lược đồ JSON và nội dung đầu vào của backend, qua [Responses input-token API](https://developers.openai.com/api/docs/guides/token-counting). API này trả số token chính xác trước khi gửi yêu cầu sinh. Tổng hai bước là mức trần: khi sàng lọc loại nguồn, bước tạo bản nháp có thể dùng ít đoạn hơn.
- Tệp [final.json](./final.json) giữ từng ID kỳ vọng, thứ hạng, nhãn lỗi, số token và thời gian từng truy vấn. [baseline.json](./baseline.json) giữ kết quả trước SCRUM-59 trên cùng bộ 29 câu.

## Kết quả

| Cấu hình | Nhóm căn cứ tìm được | Recall | Token đầu vào hai bước | Tiết kiệm so với Top-10 | Trung vị API | P95 API |
|---|---:|---:|---:|---:|---:|---:|
| Top-5 | 37/38 | 97,37% | 98.192 | 50,70% | 30,67 ms | 104,27 ms |
| Top-10 | 38/38 | 100% | 199.192 | — | 26,46 ms | 129,95 ms |
| Tự chọn 5/10 | 38/38 | 100% | 116.484 | 41,52% | 32,03 ms | 123,40 ms |

So với mốc SCRUM-50, Top-5 tăng từ 35/38 lên 37/38 nhóm căn cứ; hai ca trước đây hụt `48/2024/QH15::D14::K1::Pa` và `109/2025/QH15::D15::K1::P0` nay đã vào Top-5. Top-10 giữ 38/38. Trung vị tìm kiếm giảm từ 113,37 xuống 30,67 ms ở Top-5 và từ 115,54 xuống 26,46 ms ở Top-10; thời gian P95 lần lượt giảm từ 275,44 xuống 104,27 ms và từ 250,05 xuống 129,95 ms.

Khuyến nghị dùng giới hạn tự chọn: truy vấn hỏi nhiều điều kiện/khoản được mở Top-10, truy vấn hẹp dùng Top-5. Trong bộ đo này, cách đó giữ đủ 38/38 nhóm căn cứ và giảm 41,52% token so với luôn gửi Top-10.

Để giữ tương thích, `GET /sources/search` vẫn mặc định Top-10; gửi `adaptive=true` để yêu cầu tự chọn 5/10. Luồng `/research` dùng chính sách tự chọn khi request không ghi `limit`.

## Ca cần theo dõi và nguồn bổ sung

- Top-5 còn một lỗi thứ hạng: `SCRUM50-ACC-02`, nhóm `A2-K4-P0` (`48/2024/QH15::D14::K4::P0`) đứng hạng 6 nên rớt khỏi Top-5. ID vẫn có trong DB và được Top-10 tìm thấy; không phải thiếu nguồn hoặc bị bộ lọc loại.
- Top-5 không còn ca nào bị phân loại `missing_source` hoặc `filtered_out`; Top-10 và tự chọn không còn nhóm căn cứ bị hụt.
- Truy vấn API có bộ lọc VAT, kỳ `2025-08`, số hiệu `181/2025/NĐ-CP` và Điều 26 tìm được ID Điều 26 ở hạng 1. Lượt đầu lạnh mất 866,93 ms do khởi tạo chỉ mục; đây không nằm trong các mẫu ấm ở bảng trên.
- Truy vấn API với `69/2025/TT-BTC` tìm được văn bản ở hạng 1 (95,60 ms). Khi đọc toàn văn chính thức, không tìm thấy quy định thanh toán không dùng tiền mặt như mô tả trong ghi chú khoảng trống cũ. Vì vậy `ACC-02-MISSING-CIRCULAR` được phân loại lại; không dùng Thông tư 69 làm căn cứ thanh toán. Ghi chú SCRUM-50 nêu Điều 26 Nghị định 181 cho nội dung này.
- Nghị định 181 trong bộ dữ liệu là nguyên bản có hiệu lực từ 2025-07, phù hợp kỳ đánh giá 2025-08; metadata đánh dấu đã được sửa đổi/bổ sung để tránh coi đây là bản hiện hành đầy đủ tại ngày chạy.
- Hai ca bộ lọc thời gian PIT được chạy riêng. Ca kỳ thuế 2025 còn 210 đoạn ứng viên; ca ngày nghiên cứu 2026-07-01 còn 366. Hai ca này chỉ là kiểm tra truy vấn, không có ID vàng nên không tuyên bố độ chính xác của bộ lọc từ chúng.

## Chạy lại

Lệnh nạp bên dưới đọc manifest, kiểm tra SHA-256 và số đoạn, rồi chỉ thêm nguồn khi chưa có. Khi dữ liệu đã khớp, lệnh bỏ qua nguồn; nếu cùng số hiệu nhưng nội dung/metadata khác, lệnh dừng để tránh ghi đè ID trích dẫn.

```powershell
docker compose exec -T backend python -m data_pipeline.ingest_supplemental_sources
```

Lệnh benchmark gọi API tìm kiếm đang nối PostgreSQL, chạy mỗi câu ba lần cho ba cấu hình, và đếm token qua API input-token. `--revision` ghi commit mã; `--snapshot-version` và `--snapshot-chunks` ghi nhận snapshot gốc trước phần bổ sung.

```powershell
docker compose exec -T backend python /app/evaluation/reports/scrum59/benchmark_api.py `
  --label scrum59-postgres-v2.0-supplement-1 `
  --output /tmp/scrum59/final.json `
  --repeats 3 `
  --count-tokens `
  --revision 2f13efe `
  --snapshot-version v2.0-scrum49+supplement-scrum59-v1 `
  --snapshot-chunks 1676
```
