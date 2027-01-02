# SCRUM-47 — Gemini qua guardrails

## Trạng thái bàn giao

Đã viết native Gemini generateContent adapter, cấu hình callback, kiểm tra lỗi an toàn,
audit ở API và chương trình kiểm chứng ba trạng thái. Chưa có API key, model/ngân sách
chưa được nhóm chốt: **chưa gọi Gemini thật, chưa nghiệm thu provider thật**.
Kiểm thử HTTP giả lập chỉ chứng minh code và hợp đồng giao thức.

Base chính xác: `7410335db9abd3e4618c1987dd3b995502e8c044` (backend SCRUM-44).
Không thay đổi điều kiện đủ căn cứ hoặc cho phép AI tự duyệt.

## Chạy ngay, chưa cần key (PowerShell, từ gốc repo)

```powershell
$env:PYTHONPATH = ".;backend"
.\.venv312\Scripts\python.exe -X utf8 -m pip install -r backend/requirements.txt
.\.venv312\Scripts\python.exe -m pytest -q
.\.venv312\Scripts\python.exe -m ai_engine.providers.validate_scrum47 --output .local-scrum47/offline-01.json
```

Offline runner dùng httpx.MockTransport, không đọc key, không gọi Google. Kiểm tra:
đủ căn cứ giả lập → draft (hai lần gọi giả lập); thiếu kỳ thuế → clarify (0 lần gọi);
không có nguồn → abstain (0 lần gọi). Report bắt buộc `mode=offline`, `live_verified=false`.
Không ghi đè báo cáo cũ; đổi tên `offline-02.json` khi chạy lại.

## Khi nhóm cấp key/model

Dùng Google AI Studio Gemini API; adapter này không hỗ trợ Vertex AI/OAuth.
Key chỉ cấu hình ở backend/server, không gửi vào frontend, Jira, PR hay ảnh minh chứng.
Native adapter dùng `x-goog-api-key` và endpoint cố định Google; không dùng endpoint Copilot.
Các biến `RESEARCH_AI_*` đã có sẵn trong cấu hình triển khai SCRUM-45.

Tạo `backend/.env` riêng, giữ cấu hình database/auth hiện có và thêm:

```dotenv
RESEARCH_ASSESSOR=ai_engine.guardrails.gemini_assessor:assess
RESEARCH_COMPLETION=ai_engine.providers.gemini:complete
RESEARCH_AI_ENABLED=true
RESEARCH_AI_MODEL=THAY_BANG_MODEL_NHOM_CHOT
RESEARCH_AI_API_KEY=CHI_DIEN_TRONG_FILE_LOCAL
RESEARCH_AI_TIMEOUT=30
RESEARCH_AI_MAX_TOKENS=4096
```

Không có model mặc định. Xác nhận model hỗ trợ JSON và hạn mức thực tế của project.
Không cam kết free tier còn quota; số lần gọi giới hạn không phải giới hạn tiền.
Backend và runner đọc `.env` theo thư mục chạy. Luân khởi động backend từ `backend/`,
PYTHONPATH gồm gốc repo; khởi động lại backend sau đổi callback/env.
Nếu chạy runner từ gốc, nạp biến môi trường server vào terminal thay vì chép key vào repo.

Luân/Quân chọn ba ca từ snapshot dùng demo, xuất toàn văn nguồn sau phân quyền,
kiểm tra metadata và điền bản sao `scrum47/live-cases.template.json` vào file local.
`reviewed_by` cần người đã kiểm tra, `synthetic=false` chỉ dùng cho dữ liệu thật đã duyệt.
Trường nguồn theo `prepare_research`: `passage_id`, `legal_identifier`, `text`,
`effective_date`, `version`, `status`; có thể thêm `dieu`, `khoan`, `diem`, `expiry_date`.
Không tự sửa status sang CON_HIEU_LUC hoặc điền ngày để vượt chặn.
Thiếu ngày hiệu lực cấp đoạn/version/status đáng tin → temporal_unknown → abstain là đúng.
Template chưa phải bộ ca nghiệm thu, đặc biệt ca draft chưa có nguồn.

```powershell
# Chạy từ backend/ để dùng backend/.env, với PYTHONPATH đã gồm gốc repo:
..\.venv312\Scripts\python.exe -m ai_engine.providers.validate_scrum47 --live-cases ..\.local-scrum47/live-cases.json --max-calls 4 --output ..\.local-scrum47/live-01.json
```

`--live-cases` là lựa chọn chủ động gửi dữ liệu đã được pipeline che sang Google.
Chỉ dùng dữ liệu công khai/giả danh đã rà soát; regex redaction không che mọi loại PII.
Không có key/bị tắt cấu hình → BLOCKED, exit 2, live_verified=false.
Kết quả sai/HTTP lỗi → FAIL, exit 1; PASS → exit 0. Tối đa 4 lần gọi mặc định,
không retry, timeout từng HTTP request. Draft phải qua cả assessor và generator.
Clarify/no-source có thể được chặn cục bộ và không cần gọi Google — đúng thiết kế.
Không xuất nội dung câu hỏi/facts/đáp án/key vào report; chỉ hash bộ ca, trạng thái,
lý do, prompt version/hash, model yêu cầu/model trả về nếu có, token count nếu có,
thời gian và mã lỗi an toàn. Hash không thay thế hồ sơ nguồn do nhóm lưu nội bộ.

## Audit và phối hợp nghiệm thu

API `/api/v1/research` vẫn kiểm tra quyền trước tìm kiếm/gọi AI. Audit `research.guardrail`
được lưu cùng lịch sử: trạng thái/lý do, assessment_records, generator_prompt_version,
assessor_prompt_sha256 và provider_events. Event chỉ có stage/model/finish/token/time/error code;
không có key, raw body hay suy luận nội bộ. Zero-call có mảng rỗng.
ContextVar và reset trong finally tách audit giữa các request.

| Ca | An kiểm tra | Luân kiểm tra backend | Phước kiểm tra giao diện | Hiện trạng |
|---|---|---|---|---|
| Đủ căn cứ | assessor trước generator, citation trong allowlist | lưu draft, audit, mở lại history | sáu phần + nguồn, vẫn là bản nháp | Chưa thử thật |
| Thiếu dữ kiện | hỏi bổ sung đúng trường, không tạo kết luận | lưu case_facts riêng, gửi lại đúng hồ sơ | hiện câu hỏi, điền tiếp và tra cứu lại | Chưa nghiệm thu UI |
| Thiếu căn cứ | abstain, không gọi generator | answer null, reason/audit nhất quán | thông báo từ chối, không hiện kết luận cũ | Chưa thử thật |
| Lỗi provider | auth/429/timeout/JSON lỗi đều chặn | lưu mã lỗi an toàn, không rò key | thông báo an toàn, cho thử lại thủ công | HTTP giả lập đã có test |

Runner không tự chứng minh UI/history/triển khai: `frontend_backend_acceptance=NOT_RUN`
luôn được giữ, kể cả live_verified=true. Sau chạy API thật, ghi người kiểm tra,
commit/snapshot, case, kết quả và ảnh UI đã che thông tin vào Jira.

## Giới hạn cần chốt phạm vi demo

- Chưa có key/model/quota/ngân sách nên chưa có bằng chứng Gemini thật.
- Metadata nguồn chưa rõ hiệu lực phải tiếp tục bị chặn; không ép model trả lời.
- Assessor là LLM có thể sai về tính áp dụng; trích dẫn đúng ID không chứng minh lập luận đúng.
- Không retry tự động, không streaming/tool calls; output bị cắt hoặc safety block → abstain.
- Hạn mức model có thể khác; MAX_TOKENS hiện là trần token đầu ra, không bảo đảm độ dài đủ.
- Chưa xác nhận UI trên server của Phước/Luân, snapshot chung và các lỗi còn lại.

## Jira / PR

Trước có key: ghi “Hoàn tất code và kiểm thử offline; đang chờ cấu hình và nghiệm thu Gemini thật”.
Giữ In Progress hoặc In Review theo quy trình nhóm; chưa ghi Done toàn bộ SCRUM-47.
Đính kèm output pytest và report offline (có nhãn offline). Không dùng ảnh mock làm bằng chứng live.
Sau có key: chạy live runner + ba ca API/UI; ghi lỗi/giới hạn còn lại trước chốt demo.

Tài liệu giao thức:
- https://ai.google.dev/api/generate-content
- https://ai.google.dev/gemini-api/docs/structured-output
