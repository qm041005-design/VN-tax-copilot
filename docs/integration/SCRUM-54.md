# SCRUM-54: hoàn thiện tích hợp GPT và chất lượng trả lời pháp luật thuế

Tài liệu cho người review và hội đồng. Mọi thay đổi nằm trong `ai_engine/guardrails/`, `ai_engine/providers/`,
một chỗ nhỏ ở `ai_engine/synthesis/backend_adapter.py` và hai dòng ở `backend/app/api/v1/research.py`.

## Đối chiếu yêu cầu của ticket

| Yêu cầu | Thực hiện | Mã nguồn | RFP |
|---|---|---|---|
| Phân biệt tra cứu điều luật và tư vấn tình huống | `classify_intent` (mặc định bảo thủ: tình huống) | `guardrails/intent.py` | RES 01, AI 04 |
| Khắc phục hỏi bổ sung không cần thiết | Câu tra cứu không bị hỏi dữ kiện tình huống; vẫn bắt buộc kỳ thuế và vẫn qua assessor | `guardrails/research.py` | AT 04 |
| Phản hồi sáu phần, kiểm soát trích dẫn và nguồn | Cảnh báo phần trống; chặn Điều/Khoản/Điểm, số hiệu, trích đoạn không có trong nguồn được dẫn | `guardrails/grounding.py` | RES 03, CIT 01-03, CIT 08, AT 02 |
| Theo dõi token, chi phí, thời gian | Sự kiện mỗi lần gọi + tổng hợp lưu vào audit (`provider_summary`) | `providers/audit.py`, `providers/chat_json.py` | ARC 03, ARC 04, OPS 01, AT 07 |
| Xử lý lỗi API, hết hạn mức | Mã lỗi `provider_quota`, thử lại có giới hạn, thông báo tiếng Việt cố định | `providers/retry.py`, `guardrails/provider_errors.py` | ARC 03, ARC 06 |
| Phản hồi sai cấu trúc | Mã chặn `invalid_citations_or_output`; tùy chọn gọi lại kèm lời nhắc sửa lỗi | `guardrails/repair.py` | AI 03 |

## Dùng OpenAI (hoặc endpoint tương thích Chat Completions)

`backend/.env`:

```
RESEARCH_ASSESSOR=ai_engine.guardrails.llm_assessor:assess
RESEARCH_COMPLETION=ai_engine.providers.chat_json:complete
RESEARCH_AI_ENABLED=true
RESEARCH_AI_URL=https://api.openai.com/v1/chat/completions
RESEARCH_AI_MODEL=<model đã được nhóm phê duyệt>
RESEARCH_AI_API_KEY=<khóa máy chủ, không commit>
```

Gọi OpenAI là xử lý ngoài Việt Nam: cần nhóm phê duyệt (RFP VN 04). Redaction chạy trước khi gửi.
Không có chuyển nhà cung cấp tự động khi lỗi (RFP ARC 08): đổi provider là thay cấu hình có chủ đích.

## Cấu hình mới (đều có giá trị mặc định an toàn)

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `RESEARCH_AI_MAX_RETRIES` | 1 | Số lần thử lại lỗi tạm thời (429, 5xx, mạng); 0-3, 0 = tắt |
| `RESEARCH_AI_RETRY_BACKOFF` | 1 | Giây chờ lần đầu, nhân đôi; tối đa chờ 5 giây, tổng tối đa 15 giây |
| `RESEARCH_AI_REPAIR_RETRIES` | 0 | Gọi lại khi sai cấu trúc kèm lời nhắc sửa; 0-2, 0 = tắt |
| `RESEARCH_GROUNDING_MODE` | block | `block` chặn kết quả; `warn` giữ bản dự thảo và thêm cảnh báo |
| `RESEARCH_AI_PRICE_INPUT_PER_1M`, `..._OUTPUT_PER_1M`, `..._CURRENCY` | trống | Có giá thì audit có `estimated_cost`; không có bảng giá mặc định |

## Hành vi cần biết

- Thử lại chỉ áp dụng cho `chat_json` (OpenAI-compatible). Timeout KHÔNG thử lại để giữ độ trễ p95 (AT 07).
  429 do hết hạn mức (`insufficient_quota`) KHÔNG thử lại và trả `provider_quota` với thông báo riêng.
- Audit mỗi yêu cầu có `provider_events` (từng lần gọi) và `provider_summary` (số lần gọi, lỗi, retry, token,
  thời gian, chi phí ước tính). Chỉ giữ trường trong allowlist: không prompt, không phản hồi, không khóa API.
  Token của lượt bị cắt hoặc sai định dạng vẫn được ghi vì vẫn tốn chi phí.
- Kiểm tra căn cứ (`grounding.py`) chỉ phát hiện gán nhầm/bịa mặt chữ trong mục authority/analysis. Nó không chứng minh
  nguồn "hỗ trợ" nhận định về mặt pháp lý; chuyên gia vẫn thẩm định (RFP: validator không phải thẩm định viên).
  Nếu thấy chặn nhầm khi demo, đặt `RESEARCH_GROUNDING_MODE=warn` và báo lại để chỉnh quy tắc.
- Gemini dùng chung bộ ghi telemetry (token, chi phí, thời gian) nhưng chưa có thử lại tự động.

## Kiểm thử

```
python -m pytest tests/guardrails backend/tests -q
```

Test mới: `test_scrum54_intent.py`, `test_scrum54_grounding.py`, `test_scrum54_telemetry.py`,
`test_scrum54_provider_errors.py`, `test_scrum54_repair.py` và `backend/tests/test_scrum54_telemetry.py`.
Không có test nào gọi mạng thật.
