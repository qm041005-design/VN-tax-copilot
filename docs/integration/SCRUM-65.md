# SCRUM-65: kiểm chứng GPT thực tế và hoàn thiện chất lượng câu trả lời nghiên cứu thuế

Công cụ: `python -m ai_engine.providers.verify_scrum65` (mã nguồn `ai_engine/providers/verify_scrum65.py`).
Bộ ca: `docs/integration/scrum65/cases.synthetic.json` (23 ca, dữ liệu GIẢ LẬP: Luật 99/2099/QH99 và các nghị định
98, 97/2099/NĐ-CP là văn bản hư cấu, không phải luật thật).

## Đối chiếu với ticket

| Việc trong ticket | Cách thực hiện | Chỉ số trong báo cáo |
|---|---|---|
| Tích hợp GPT trên bản demo chung | Cấu hình `.env` máy chủ demo theo `SCRUM-54.md`, kiểm tra bằng một yêu cầu thật (mục 4) | `provider_summary` trong audit |
| Chạy ba câu nghiệm thu và bộ mở rộng | Ba ca `acceptance=true` (draft, clarify, abstain) + 20 ca mở rộng | `acceptance_cases_pass`, bảng theo nhóm |
| Phân biệt tra cứu và tình huống | Mỗi ca có nhãn `intent`; so với `classify_intent` | `intent.accuracy` |
| Khắc phục hỏi lại/từ chối không cần thiết | Ca trả lời được phải ra `draft` | `unnecessary_refusal_rate` |
| Đủ sáu phần | Kiểm tra cả sáu phần có nội dung | `six_section_rate` |
| Điều, Khoản, Điểm và nguồn trích dẫn | Trích dẫn thuộc nguồn đã gửi; so với đáp án; chặn căn cứ không có trong nguồn | `citation_precision`, `evidence_recall`, `fabricated_citations`, `grounding_blocked` |
| Thiếu căn cứ, nguồn mâu thuẫn, nguồn không tồn tại | Nhóm `insufficient_evidence`, `conflict`, `nonexistent_source` (+ `injection`) | `refusals.correct_rate`, `forbidden_hits` |
| Đo token, chi phí, thời gian, tỷ lệ lỗi | Lấy từ telemetry của SCRUM-54 | mục `ops` |
| Phối hợp Thanh tối ưu số đoạn gửi cho GPT | Quét top-k (`--sweep`) | bảng "Quét số đoạn gửi cho model" |
| Bàn giao kết quả | `--output` (JSON) và `--markdown` (báo cáo đọc được) | cả hai file |

## Cách chạy

1. Tự kiểm tra công cụ, KHÔNG gọi mạng, dùng "GPT giả" đi qua đúng `chat_json` (báo cáo ghi rõ không phải kiểm chứng thật):

```
python -m ai_engine.providers.verify_scrum65 --cases docs/integration/scrum65/cases.synthetic.json --output reports/scrum65-offline.json --markdown reports/scrum65-offline.md --sweep 3,5,8,10
```

2. Kiểm chứng GPT thật. Điều kiện: nhóm đã phê duyệt xử lý ngoài Việt Nam (RFP VN 04), `backend/.env` đã cấu hình
`RESEARCH_AI_ENABLED=true`, URL, model, khóa, và bảng giá (để có chi phí). Chỉ gửi dữ liệu GIẢ LẬP; công cụ từ chối manifest
không có `data_classification = synthetic_permitted`.

```
python -m ai_engine.providers.verify_scrum65 --cases docs/integration/scrum65/cases.synthetic.json --output reports/scrum65-live-20261224.json --markdown reports/scrum65-live-20261224.md --sweep 3,5,8,10 --max-calls 250 --live
```

`--max-calls` là trần số lần gọi model (mỗi ca tối đa 2 lần gọi; ca hỏi thiếu dữ kiện không tốn lần nào). Vượt trần thì
dừng, báo `BLOCKED`. Nên chạy 1 mức k trước (`--sweep 10`) để xem chi phí rồi mới quét nhiều mức. Mã thoát: 0 đạt mọi mục tiêu,
1 có mục tiêu chưa đạt, 2 bị chặn (cấu hình, ngân sách, manifest). `live_verified` chỉ là `true` khi chạy `--live` và đạt mọi mục tiêu.

## Đọc báo cáo

Mục tiêu đề xuất (RFP AT 04, AT 07; không phải cam kết hợp đồng): ca nghiệm thu đạt hết; trả lời được ra dự thảo >= 90%;
từ chối/hỏi lại đúng >= 90%; không có trích dẫn bịa hoặc nội dung cấm; đủ sáu phần >= 95%; phân biệt ý định >= 90%;
lỗi mỗi yêu cầu <= 1%; p95 độ trễ <= 30 giây. Ca chưa đạt được liệt kê kèm lý do (`reason`). Đây là phần việc "khắc phục":
ca nào hỏi lại/từ chối không cần thiết thì sửa prompt, quy tắc phân loại hoặc số đoạn gửi, rồi chạy lại.

Lần chạy đầu của công cụ đã phát hiện một lỗi thật: cụm "trường hợp nào" trong câu tra cứu bị coi là tình huống, gây hỏi bổ sung
không cần thiết. Đã sửa trong `intent.py` và thêm test.

## Tích hợp trên bản demo chung

1. Đặt biến môi trường cho dịch vụ backend của bản demo (chỉ trong môi trường máy chủ hoặc `.env`, không commit): `RESEARCH_ASSESSOR`,
   `RESEARCH_COMPLETION`, `RESEARCH_AI_ENABLED`, `RESEARCH_AI_URL`, `RESEARCH_AI_MODEL`, `RESEARCH_AI_API_KEY` và các biến giá.
   Kiểm tra `docker-compose.yml` truyền các biến này vào container backend.
2. Khởi động lại backend, gửi một yêu cầu tra cứu trên giao diện demo, rồi xem audit:

```sql
SELECT created_at, detail->>'status' AS status, detail->>'reason' AS reason,
       detail->'provider_summary'->>'calls' AS calls,
       detail->'provider_summary'->>'total_tokens' AS tokens,
       detail->'provider_summary'->>'estimated_cost' AS cost,
       detail->'provider_summary'->>'duration_ms' AS provider_ms
FROM audit_logs WHERE action = 'research.guardrail' ORDER BY created_at DESC LIMIT 20;
```

Có dòng với `calls = 2` và `tokens > 0` là GPT đã được gọi qua demo chung.

## Tối ưu số đoạn gửi cho GPT (phối hợp bạn Thanh)

Số đoạn gửi cho model chính là `limit` của `POST /api/v1/research` (mặc định 10, tối đa 50). Bước đánh giá căn cứ gửi TOÀN BỘ
`limit` đoạn cho model, nên chi phí tăng gần tuyến tính theo `limit`. Bảng quét trên bộ ca giả lập cho thấy
độ đánh đổi, nhưng thứ hạng trong bộ ca là dựng sẵn, nên k gợi ý chỉ mang tính minh họa. Để chốt k thật:
chạy các câu hỏi của bộ nghiệm thu trên demo với `limit` = 3, 5, 8, 10, đọc `provider_summary` trong audit cho từng lần,
và xem đoạn căn cứ đúng nằm ở thứ hạng nào theo BM25. Chọn k nhỏ nhất mà căn cứ cần thiết vẫn nằm trong top-k.
Hướng tối ưu khác cho Thanh: rút ngắn đoạn trích (chunk), loại đoạn trùng, đưa đoạn có hiệu lực lên trước.

## Giới hạn

- Dữ liệu giả lập, không chứng minh độ đúng pháp lý trên luật thật; chuyên gia vẫn thẩm định.
- Mỗi mức k chạy một lần; GPT không xác định hoàn toàn nên nên chạy lặp để xem độ dao động trước khi kết luận.
- "GPT giả" ở chế độ offline chỉ để kiểm tra công cụ; kết quả offline KHÔNG được dùng làm bằng chứng cho ticket.
