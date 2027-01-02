# API CONTRACT – Backend ↔ Frontend / AI

Tài liệu mô tả **đúng code hiện tại** của backend (`backend/app/api/v1`, `backend/app/schemas`).
Cập nhật theo ma trận phân quyền **v1.2** (30/12/2026). Ví dụ JSON lấy từ lần chạy thật, không viết tay.
Swagger luôn khớp code: http://localhost:8000/docs (bản demo Docker: http://localhost:18045/docs).

---

## 1. Quy ước chung

| Mục | Quy ước |
|---|---|
| Địa chỉ gốc | `http://localhost:8000/api/v1` (riêng `/health` nằm ngoài `/api/v1`) |
| Định dạng | JSON UTF-8, trừ API xuất file (`.docx`, `.pdf`, `.json`, `.csv`) |
| Xác thực | Mọi API (trừ `/health`, `/auth/login`) cần header `Authorization: Bearer <token>`. Token lấy từ 1 trong 3 nguồn: **Keycloak SSO + MFA** (3.26), **đăng nhập mật khẩu** `POST /auth/login` (3.16), hoặc token cố định cho test. Token cố định thử nghiệm: `dev-token-alice-0001` (tổ chức `thtax`, vai trò researcher), `dev-token-bob-0002` (tổ chức `other`) – cấu hình ở `AUTH_TOKENS` trong `backend/.env`, dạng `token:user:tenant[:vai trò]`, nhiều vai trò nối bằng `+` (vd `researcher+reviewer`) |
| Vai trò | `researcher`: tạo hồ sơ, tra cứu, sửa, gửi thẩm định. `reviewer`: duyệt / từ chối hồ sơ được phân công. `admin`: quản trị tài khoản và cấp quyền, **không** tự duyệt (muốn duyệt phải được cấp thêm `reviewer`). `auditor`: chỉ xem, mọi thao tác ghi → 403. Tải Word / PDF / JSON: phải được cấp riêng trên từng hồ sơ (3.19). Bảng đầy đủ: 3.21. Hỏi vai trò qua `GET /me` |
| Mã request | Mỗi response có header `X-Request-ID` (client gửi kèm được, 8–64 ký tự `A-Za-z0-9._-`); mọi dòng audit ghi kèm mã này |
| Tổ chức (tenant) | Lấy từ token, **client không gửi**. Mỗi người chỉ thấy hồ sơ của tổ chức mình |
| ID | Hồ sơ, lượt tra cứu: UUID. Đoạn luật (`source_id`): chuỗi số, vd `"1"` |
| Thời gian | `created_at`, `updated_at`, `effective_date`...: ISO 8601 không múi giờ, vd `2026-11-19T14:09:34.206485` |
| Sắc thuế | `VAT` (GTGT), `CIT` (TNDN), `PIT` (TNCN). Giá trị khác → 422 |
| Kỳ thuế | `YYYY`, `YYYY-MM` hoặc `YYYY-Q1..Q4` (vd `2026`, `2026-03`, `2026-Q1`). Sai dạng → 422 |
| CORS | Cho phép `http://localhost:3000`. JS đọc được header `X-Total-Count`, `Content-Disposition`, `X-Request-ID` |

### Mã lỗi

Mọi lỗi trả `{"detail": ...}`. `detail` là **chuỗi tiếng Việt** (hiện thẳng cho người dùng), riêng lỗi 422 do sai kiểu dữ liệu là **mảng** các lỗi từng trường.

| Mã | Khi nào | Ví dụ `detail` | Frontend nên |
|---|---|---|---|
| 401 | Thiếu / sai / hết hạn token, đã đăng xuất, tài khoản bị khóa | `"Chưa đăng nhập hoặc token không hợp lệ"` | Xóa token, về màn hình đăng nhập |
| 403 | Vai trò không đủ quyền (không phải chuyên viên mà ghi dữ liệu, chuyên viên phê duyệt, xuất file khi hồ sơ chưa cấp quyền xuất) | `"Chỉ chuyên gia thẩm định (reviewer) được phê duyệt"` | Ẩn/khóa nút tương ứng |
| 404 | Hồ sơ / lượt tra cứu / nguồn không có **hoặc thuộc tổ chức khác** | `"Không tìm thấy hồ sơ vụ việc"` | Báo không tìm thấy, về danh sách |
| 409 | Ghi vào hồ sơ đã lưu trữ; xuất Word lượt không xuất được; xuất PDF / gửi ra ngoài bản chưa duyệt; sai bước thẩm định (duyệt khi chưa gửi, sửa khi đang chờ duyệt, thu hồi bản đã duyệt) | `"Hồ sơ đã lưu trữ, chỉ được xem"` | Hiện `detail` |
| 422 | Dữ liệu gửi lên sai | `"Kỳ thuế cần dạng YYYY, YYYY-MM hoặc YYYY-Q1..Q4."` hoặc mảng `[{"loc": ["body","title"], "msg": "..."}]` | Chuỗi: hiện luôn. Mảng: nối các `msg` |
| 429 | Tra cứu quá số lượt / giờ | `"Đã dùng hết 60 lượt tra cứu trong 1 giờ, thử lại sau"`, header `Retry-After` (giây) | Hiện `detail`, khóa nút tra cứu tới hết `Retry-After` |
| 503 | Máy chủ chưa xuất được PDF (thiếu LibreOffice) | `"Máy chủ chưa cài LibreOffice nên chưa xuất được PDF"` | Gợi ý tải Word |

---

## 2. Danh sách API

| # | Method + đường dẫn | Việc | Thành công |
|---|---|---|---|
| 1 | `POST /matters` | Tạo hồ sơ | 201 `Matter` |
| 2 | `GET /matters` | Danh sách hồ sơ (lọc, phân trang) | 200 `MatterList` |
| 3 | `GET /matters/{id}` | Chi tiết hồ sơ + quyền xuất của người gọi | 200 `MatterDetail` |
| 4 | `PATCH /matters/{id}` | Sửa hồ sơ | 200 `Matter` |
| 5 | `DELETE /matters/{id}` | Lưu trữ hồ sơ (xóa mềm) | 200 `Matter` |
| 6 | `POST /research` | **Tra cứu** trong hồ sơ, tự lưu vào lịch sử | 201 `ResearchResponse` |
| 7 | `GET /matters/{id}/history` | Lịch sử tra cứu của hồ sơ | 200 `HistoryItem[]` |
| 8 | `GET /matters/{id}/history/{history_id}/export` | **Tải báo cáo Word / PDF** của 1 lượt tra cứu (`?format=pdf`) | 200 file `.docx` / `.pdf` |
| 9 | `POST /matters/{id}/history` | Lưu tay 1 lượt tra cứu (không qua tìm kiếm) | 201 `HistoryItem` |
| 10 | `GET /sources/search` | Tìm đoạn luật | 200 `SourceHit[]` |
| 11 | `GET /sources/{source_id}` | Nguyên văn 1 đoạn luật | 200 `SourceDetail` |
| 12 | `GET /health` | Kiểm tra server, DB, AI đã bật chưa | 200 |
| 13 | `POST /matters/{id}/history/{history_id}/review` | **Phê duyệt / từ chối** bản đã gửi thẩm định (reviewer; không tự duyệt bản mình soạn, sửa hoặc gửi) | 200 `HistoryItem` |
| 14 | `GET /matters/{id}/export` | Xuất hồ sơ + toàn bộ lịch sử dạng JSON / CSV (`?format=csv`) | 200 file `.json` / `.csv` |
| 15 | `GET /me` | Người đang đăng nhập, vai trò, `can_review` | 200 |
| 16 | `POST /auth/login` | **Đăng nhập**, nhận token có hạn (không cần token) | 200 |
| 17 | `POST /matters/{id}/history/{history_id}/revisions` | **Sửa bản nháp** → phiên bản mới, phải duyệt lại | 201 `HistoryItem` |
| 18 | `GET /admin/users` | **Quản trị:** danh sách nhân viên | 200 `AdminUser[]` |
| 19 | `POST /admin/users` | **Quản trị:** thêm tài khoản | 201 `AdminUser` |
| 20 | `PATCH /admin/users/{user_id}` | **Quản trị:** đổi vai trò, khóa/mở khóa, đặt lại mật khẩu | 200 `AdminUser` |
| 21 | `GET /admin/matters/{id}/access` | **Quản trị:** ai được cấp quyền hồ sơ | 200 `MatterAccess[]` |
| 22 | `PUT /admin/matters/{id}/access/{user_id}` | **Quản trị:** cấp quyền / phân công thẩm định | 200 `MatterAccess` |
| 23 | `DELETE /admin/matters/{id}/access/{user_id}` | **Quản trị:** thu hồi quyền | 204 |
| 24 | `GET /audit` | Nhật ký hoạt động (quản trị; kiểm toán theo hồ sơ) | 200 `AuditEntry[]` |
| 25 | `GET /audit/verify` | Kiểm tra nhật ký có bị sửa / xóa dòng (chuỗi hash) | 200 |
| 26 | `POST /matters/{id}/history/{history_id}/submit` | **Gửi thẩm định** bản nháp (chuyên viên), khóa sửa | 200 `HistoryItem` |
| 27 | `POST /auth/logout` | **Đăng xuất**, mọi token của tài khoản hết hiệu lực | 204 |
| 28 | `POST /matters/{id}/history/{history_id}/withdraw` | **Rút lại** bản đã gửi thẩm định (người gửi), về bản nháp | 200 `HistoryItem` |
| 29 | `GET /reviews/pending` | **Hàng chờ thẩm định** của người thẩm định (số ở header `X-Total-Count`) | 200 `ReviewQueueItem[]` |
| 30 | `GET` / `POST /matters/{id}/saved-searches`, `DELETE .../{search_id}` | **Lưu tìm kiếm** để chạy lại (RES 08) | 200 / 201 / 204 |
| 31 | `GET` / `POST /matters/{id}/history/{history_id}/notes`, `DELETE .../{note_id}` | **Ghi chú** trên lượt tra cứu (RES 08) | 200 / 201 / 204 |
| 32 | `PUT /admin/matters/{id}/legal-hold` | **Quản trị:** giữ hồ sơ theo yêu cầu pháp lý | 200 `Matter` |
| 33 | `DELETE /admin/matters/{id}` | **Quản trị:** xóa hẳn hồ sơ đã lưu trữ (DAT 05) | 200 |
| 34 | `GET` / `POST /matters/{id}/documents` | **Tài liệu khách hàng:** danh sách / tải lên PDF, DOCX (SCRUM-72) | 200 `MatterDocument[]` / 201 `MatterDocument` |
| 35 | `GET` / `DELETE /matters/{id}/documents/{document_id}` | Tải tệp gốc / xóa hẳn | 200 file / 204 |
| 36 | `GET /matters/{id}/documents/search?q=` | Tìm trong tài liệu của đúng hồ sơ này | 200 `DocumentHit[]` |

Ghép với giao diện 3 cột: cột trái = 1, 2, 5; cột giữa = 6, 7, 8; cột phải (xem nguồn) = 10, 11.

---

## 3. Chi tiết từng API

### 3.1 Tạo hồ sơ – `POST /matters` → 201

```json
{ "title": "Khấu trừ VAT đầu vào Q1/2026", "client_name": "Công ty TNHH ABC",
  "description": null, "tax_types": ["VAT"], "tax_period": "2026-Q1",
  "allowed_recipients": ["ketoan@abc.vn"] }
```

| Trường | Bắt buộc | Ràng buộc |
|---|---|---|
| `title`, `client_name` | ✔ | 1–255 ký tự, không được toàn dấu cách |
| `description` | | chuỗi |
| `tax_types` | | mảng `VAT`/`CIT`/`PIT`, mặc định `[]` |
| `tax_period` | | tối đa 32 ký tự |
| `allowed_recipients` | | Người nhận được phép khi gửi báo cáo ra ngoài (KT09), tối đa 20, tự viết thường và bỏ trùng. Mặc định `[]` |

Trả về `Matter`:

```json
{
  "id": "0ae215fc-3c46-4fe3-aa57-29c651f579ff",
  "tenant_id": "thtax",
  "title": "Khấu trừ VAT đầu vào Q1/2026",
  "client_name": "Công ty TNHH ABC",
  "description": null,
  "tax_types": ["VAT"],
  "tax_period": "2026-Q1",
  "allowed_recipients": ["ketoan@abc.vn"],
  "legal_hold": false,
  "status": "active",
  "created_by": "alice",
  "created_at": "2026-11-19T14:09:34.206485",
  "updated_at": "2026-11-19T14:09:34.206488"
}
```

### 3.2 Danh sách hồ sơ – `GET /matters` → 200

| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `status` | `active` | `active` \| `archived` \| `all` |
| `q` | | Tìm trong tên hồ sơ **hoặc** tên khách hàng (không phân biệt hoa thường) |
| `limit` | 20 | 1–100 |
| `offset` | 0 | ≥ 0 |

Sắp xếp: hồ sơ cập nhật gần nhất lên đầu.

**Ai thấy hồ sơ nào (RFP SEC 01):** mỗi người chỉ thấy hồ sơ **do mình tạo** hoặc **được quản trị cấp quyền / phân công** (mục 3.19). `admin` thấy **danh sách và thông tin** mọi hồ sơ (danh sách, chi tiết, sửa tên, lưu trữ) để phân công, nhưng muốn đọc **nội dung** (lịch sử, Word, JSON) thì phải được **quản trị khác** cấp quyền (tự cấp → 409, Q03, Q15). Áp dụng cho **mọi** API có `{id}` hồ sơ. Xem bảng quyền ở mục 3.21.

```json
{ "items": [ { ...Matter... } ], "total": 1, "limit": 20, "offset": 0 }
```

### 3.3 Chi tiết – `GET /matters/{id}` → 200 `MatterDetail`

`Matter` thêm `can_export` và `can_export_json`: quyền xuất của **người đang gọi** trên hồ sơ này. Giao diện dùng 2 trường này để bật / tắt nút Word, PDF (`can_export`) và JSON, CSV (`can_export_json`), không lấy từ `GET /me`. PDF còn cần bản đã `approved`.

Không có, thuộc tổ chức khác, hoặc chưa được cấp quyền → 404 (không lộ là hồ sơ có tồn tại). `id` không phải UUID → 422.

### 3.4 Sửa – `PATCH /matters/{id}` → 200 `Matter`

Chỉ gửi trường muốn đổi, trường không gửi giữ nguyên.
- `description`, `tax_period` gửi `null` = xóa giá trị.
- `title`, `client_name`, `tax_types` gửi `null` → 422.
- Hồ sơ đã lưu trữ → 409.

### 3.5 Lưu trữ – `DELETE /matters/{id}` → 200 `Matter`

Không xóa thật: `status` thành `"archived"`. Hồ sơ lưu trữ vẫn xem được (3.3, 3.7, 3.8) nhưng **không** sửa, tra cứu hay lưu lịch sử được (409). Gọi lại trên hồ sơ đã lưu trữ vẫn trả 200.

### 3.6 Tra cứu – `POST /research` → 201

Luồng: kiểm tra quyền ghi hồ sơ → lọc và tìm đoạn luật (BM25) → chạy guardrails → **lưu 1 lượt vào lịch sử** → trả kết quả.

```json
{ "matter_id": "0ae215fc-3c46-4fe3-aa57-29c651f579ff",
  "question": "Mức thuế suất 10% áp dụng cho hàng hóa nào?",
  "tax_type": "VAT",
  "tax_period": null,
  "research_as_of": null,
  "material_facts": "Công ty bán máy tính cho doanh nghiệp trong nước",
  "clarification_scenario": "goods_rate",
  "case_facts": { "goods_description": "Máy tính xách tay", "transaction_type": "Bán trong nước",
                  "transaction_date": "2026-03" },
  "doc_type": null,
  "limit": 10 }
```

| Trường | Bắt buộc | Ý nghĩa |
|---|---|---|
| `matter_id` | ✔ | Hồ sơ đang mở |
| `question` | ✔ | 1–2000 ký tự |
| `tax_type` | | Có gửi → **chỉ** tìm văn bản đã gán nhãn sắc thuế đó |
| `tax_period` | | Bỏ trống → dùng kỳ thuế của hồ sơ. Lọc văn bản (và từng đoạn) có hiệu lực trong kỳ |
| `research_as_of` | | Ngày `YYYY-MM-DD`, chỉ dùng khi không có kỳ thuế |
| `material_facts` | | Tình tiết vụ việc (văn bản tự do). **Thiếu thì guardrails luôn trả `clarify`** |
| `clarification_scenario` | | `goods_rate` (thuế suất hàng hóa) \| `residency` (cư trú). Bỏ trống thì guardrails tự nhận theo từ khóa trong câu hỏi |
| `case_facts` | | Dữ kiện có cấu trúc, tối đa 20 khóa, mỗi giá trị ≤ 2000 ký tự. `goods_rate`: `goods_description`, `transaction_type`, `transaction_date`. `residency`: `presence_period`, `accommodation`, `foreign_residency`. Khóa lạ → 422. **Câu hỏi thuế suất hàng hóa / cư trú mà thiếu khóa nào thì luôn `clarify`**, `clarification_questions` hỏi đúng khóa còn thiếu |
| `doc_type` | | `LUAT` \| `NGHI_DINH` \| `THONG_TU` \| `CONG_VAN` |
| `limit` | | 1–50, mặc định 10 |

Lỗi: không phải chuyên viên → 403; hồ sơ không có / khác tổ chức → 404; hồ sơ đã lưu trữ → 409; kỳ thuế sai dạng → 422; quá số lượt / giờ → 429.

**Ngoại lệ kỳ áp dụng:** văn bản có quy định "áp dụng từ kỳ tính thuế năm X" (vd khoản 2 Điều 29 Luật 109/2025/QH15 cho tiền lương, kinh doanh của cá nhân cư trú) được tìm ra từ kỳ thuế năm X dù ngày hiệu lực chung muộn hơn. Chỉ dùng khi có `tax_period` và câu hỏi đúng phạm vi; `warnings` có thêm câu ghi rõ hai mốc, frontend nên hiện câu này. `effective_date` của nguồn vẫn là ngày hiệu lực chung. `GET /sources/search` lọc giống vậy. Kỳ cả năm mà có văn bản hết hiệu lực giữa năm thì vẫn chưa trả lời, cần chọn tháng hoặc quý.

Trả về `ResearchResponse` (rút gọn):

```json
{
  "history": {
    "id": "29b491a0-2151-414a-aeb7-cbc17be67058",
    "matter_id": "0ae215fc-3c46-4fe3-aa57-29c651f579ff",
    "actor": "alice",
    "question": "Mức thuế suất 10% áp dụng cho hàng hóa nào?",
    "tax_type": "VAT",
    "tax_period": "2026-Q1",
    "research_as_of": null,
    "material_facts": null,
    "clarification_scenario": null,
    "case_facts": null,
    "answer": null,
    "citations": [
      { "source_id": "1", "title": "Luật Thuế giá trị gia tăng", "legal_identifier": "48/2024/QH15",
        "dieu": "9", "khoan": "3", "diem": null, "url": "https://vbpl.vn/48-2024-qh15" }
    ],
    "warnings": [
      "clarify: missing_context",
      "Vui lòng bổ sung tình huống, giao dịch và đối tượng áp dụng.",
      "Nguồn tìm thấy chưa xác minh đầy đủ hiệu lực, chuyển tiếp và khả năng áp dụng.",
      "Bộ lọc sắc thuế chỉ tìm văn bản đã được gán nhãn; nguồn chưa phân loại bị loại."
    ],
    "research_result": { ...giống research_result bên dưới... },
    "review_status": "draft",
    "answer_version": 1,
    "created_at": "2026-11-19T14:09:34.249266"
  },
  "sources": [ { ...SourceHit, xem 3.10... } ],
  "research_result": {
    "status": "clarify",
    "sections": { "issue": [], "facts": [], "authority": [], "analysis": [], "limitations": [], "next_steps": [] },
    "clarification_questions": ["Vui lòng bổ sung tình huống, giao dịch và đối tượng áp dụng."],
    "warnings": ["missing_context"]
  }
}
```

**Ý nghĩa các trường kết quả:**

| Trường | Ý nghĩa |
|---|---|
| `history` | Bản ghi **đã lưu** vào hồ sơ (giống 1 phần tử của 3.7). Câu hỏi và tình tiết đã được che thông tin cá nhân trước khi lưu |
| `history.answer` | Câu trả lời dạng văn bản. `null` khi chưa có câu trả lời AI |
| `history.citations` | Nguồn trích dẫn. Khi `status = draft` chỉ giữ nguồn AI thực sự dùng; trạng thái khác giữ mọi nguồn tìm được để chuyên viên tự xem |
| `history.warnings` | Cảnh báo để hiển thị: dòng `"<status>: <lý do>"`, câu hỏi cần làm rõ, lưu ý về hiệu lực và bộ lọc |
| `sources` | Mọi đoạn luật tìm được, xếp theo độ liên quan |
| `research_result` | Kết quả 6 phần (xem bảng dưới). Có ở cả `research_result` gốc và `history.research_result` |

**`research_result.status`:**

| Giá trị | Nghĩa | Hiện nay xảy ra khi |
|---|---|---|
| `clarify` | Cần người dùng bổ sung thông tin. Xem `clarification_questions` | Thiếu `material_facts`, kỳ thuế, hoặc `case_facts` của tình huống thuế suất hàng hóa / cư trú |
| `abstain` | Hệ thống từ chối trả lời | Không tìm thấy nguồn, nguồn không đủ căn cứ; hoặc server chưa cấu hình AI (`assessment_unavailable`) |
| `draft` | Có bản nháp 6 phần, mỗi ý có `citation_ids` trỏ tới `source_id` | AI (GPT, SCRUM-54) trả lời đủ căn cứ |

`sections` luôn đủ 6 khóa: `issue` (vấn đề pháp lý), `facts` (tình tiết), `authority` (căn cứ), `analysis` (phân tích), `limitations` (giới hạn), `next_steps` (bước tiếp theo). Mỗi khóa là mảng `{ "text": string, "citation_ids": string[] }`.

### 3.7 Lịch sử tra cứu – `GET /matters/{id}/history` → 200 `HistoryItem[]`

- Tham số `limit` (1–100, mặc định 20), `offset`.
- Mới nhất lên đầu. Tổng số lượt nằm ở header **`X-Total-Count`**.
- Mỗi phần tử giống `history` ở 3.6, **có `research_result`** để mở lại hồ sơ vẫn thấy kết quả 6 phần.
- Lượt lưu trước khi có tính năng này, hoặc lưu tay qua 3.9, có `research_result: null`.

### 3.8 Xuất Word / PDF – `GET /matters/{id}/history/{history_id}/export` → 200 (file)

Trả file Word của **một lượt tra cứu**, dùng module xuất báo cáo của Quân.

- Content-Type: `application/vnd.openxmlformats-officedocument.wordprocessingml.document`
- Header: `Content-Disposition: attachment; filename="bao-cao-<history_id>.docx"`
- **Word nội bộ (Q12, KT22):** bản chưa duyệt vẫn tải được Word để đọc, soát lại. Nháp / chờ duyệt đóng dấu "DỰ THẢO – CHƯA ĐƯỢC CHUYÊN GIA PHÊ DUYỆT", bị từ chối ghi "ĐÃ BỊ TỪ CHỐI – KHÔNG DÙNG LÀM CĂN CỨ" kèm lý do, bị thay thế ghi "ĐÃ CÓ PHIÊN BẢN MỚI THAY THẾ". Chân trang mọi bản ghi "Lưu hành nội bộ – không gửi khách hàng khi chưa được phê duyệt".
- **Báo cáo chính thức (Q11):** chỉ bản `approved`, nhãn "ĐÃ ĐƯỢC CHUYÊN GIA PHÊ DUYỆT" kèm người và thời điểm duyệt. File có 6 phần, câu hỏi cần làm rõ và danh sách nguồn có link.
- Cần quyền đọc hồ sơ **và** quyền xuất báo cáo (`can_export`) trên đúng hồ sơ đó (Q11). Người tạo hồ sơ mặc định có quyền xuất hồ sơ của mình. Kiểm tra lại mỗi lần tải, nên bị thu hồi là chặn ngay.
- `?format=pdf`: **chỉ bản đã duyệt** (Q11 v1.2), bản chưa duyệt → 409 `"Bản chưa duyệt chỉ tải Word nội bộ, chưa xuất PDF được"`. PDF đổi từ đúng file Word đó bằng LibreOffice (image Docker cài sẵn); máy chưa có LibreOffice → 503.
- **Frontend:** nút **Tải dự thảo (Word)** luôn hiện; nút **Tải báo cáo chính thức (PDF)** chỉ hiện khi `item.review_status === "approved"`.
- **Gửi ra ngoài (KT09):** `?channel=email&recipient=ketoan@abc.vn`. Kênh phải nằm trong `EXPORT_CHANNELS` (mặc định `tai_ve,email`), bản phải **đã duyệt** (chưa duyệt → 409), người nhận phải có trong `allowed_recipients` của hồ sơ (sửa bằng `PATCH /matters/{id}`) → sai → 403. `channel=tai_ve` (mặc định) = tải về đọc nội bộ.
- Mỗi lần xuất ghi audit log `history.export_docx` / `history.export_pdf`, kèm phiên bản, trạng thái duyệt, kênh, người nhận.

| Mã | Khi nào |
|---|---|
| 401 | Thiếu token |
| 403 | Đọc được hồ sơ nhưng chưa được cấp quyền xuất báo cáo (`"Chưa được cấp quyền xuất báo cáo cho hồ sơ này"`); kênh không được phép; người nhận không có trong `allowed_recipients` |
| 404 | Hồ sơ khác tổ chức, chưa có quyền đọc, hoặc `history_id` không thuộc hồ sơ này (kiểm tra **trước** khi tạo file) |
| 409 | Lượt cũ chưa có `research_result` (`"Lượt tra cứu chưa có kết quả 6 phần, hãy tra cứu lại để xuất"`); nguồn được trích dẫn đã bị xóa khỏi kho; xuất PDF hoặc gửi ra ngoài bản chưa duyệt |
| 503 | Xuất PDF khi máy chủ chưa có LibreOffice |
| 422 | Dữ liệu không qua kiểm tra của module Word, vd nguồn không có link `http(s)` |

Vì cần header `Authorization`, **không** mở thẳng link bằng `<a href>`. Tải bằng `fetch` + `blob`:

```ts
export async function downloadReport(matterId: string, historyId: string, format: "docx" | "pdf" = "docx") {
  const res = await fetch(`${API_URL}/matters/${matterId}/history/${historyId}/export?format=${format}`, {
    headers: { Authorization: `Bearer ${TOKEN}` },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(typeof body?.detail === "string" ? body.detail : `Xuất báo cáo thất bại: HTTP ${res.status}`);
  }
  const name = res.headers.get("Content-Disposition")?.match(/filename="(.+)"/)?.[1] ?? `bao-cao-${historyId}.${format}`;
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}
```

### 3.9 Lưu tay lịch sử – `POST /matters/{id}/history` → 201 `HistoryItem`

Dùng khi muốn ghi một lượt mà không qua tìm kiếm (frontend hiện **không** cần, `POST /research` đã tự lưu).
Body: `question` (bắt buộc), `tax_type`, `tax_period`, `research_as_of`, `material_facts`, `clarification_scenario`, `case_facts`, `answer`, `citations`, `warnings`. Gửi kèm `research_result` → 422 (kết quả 6 phần chỉ do `POST /research` tạo, tránh giả bản nháp để phê duyệt). Hồ sơ đã lưu trữ → 409.

`clarification_scenario` (`goods_rate` | `residency`) và `case_facts` được lưu **riêng** trong lịch sử (đã che thông tin cá nhân) để frontend đọc lại và gửi tiếp khi hỏi làm rõ; `material_facts` chỉ giữ văn bản tự do người dùng nhập. Lượt tra cứu lưu trước migration 006 có 2 trường này là `null`.

### 3.10 Tìm đoạn luật – `GET /sources/search` → 200 `SourceHit[]`

| Tham số | Bắt buộc | Ý nghĩa |
|---|---|---|
| `q` | ✔ | Từ khóa / câu hỏi, 1–2000 ký tự |
| `tax_type` | | `VAT`/`CIT`/`PIT` – chỉ văn bản đã gán nhãn |
| `tax_period` | | Kỳ thuế, lọc theo hiệu lực |
| `as_of` | | Ngày `YYYY-MM-DD`, dùng khi không có `tax_period` |
| `doc_type` | | `LUAT` \| `NGHI_DINH` \| `THONG_TU` \| `CONG_VAN` |
| `limit` | | 1–50, mặc định 10 |

Văn bản chưa rõ ngày hiệu lực **không** bị loại (để chuyên viên tự kiểm tra). Không tìm thấy → `[]`.

```json
[
  {
    "source_id": "1",
    "title": "Luật Thuế giá trị gia tăng",
    "legal_identifier": "48/2024/QH15",
    "dieu": "9",
    "khoan": "3",
    "diem": null,
    "url": "https://vbpl.vn/48-2024-qh15",
    "citation_path": "Khoản 3, Điều 9, 48/2024/QH15",
    "doc_type": "LUAT",
    "hierarchy_level": 1,
    "status": "CHUA_XAC_DINH",
    "effective_date": "2025-07-01T00:00:00",
    "expiry_date": null,
    "source_page": 7,
    "version": "1.0",
    "snippet": "Mức thuế suất 10% áp dụng đối với hàng hóa, dịch vụ không quy định tại khoản 1 và khoản 2 Điều này."
  }
]
```

- `hierarchy_level`: 1 Luật > 2 Nghị định > 3 Thông tư > 4 Công văn > 5 Chưa xác định.
- `status` (trạng thái pháp lý): `CHUA_XAC_DINH` \| `CON_HIEU_LUC` \| `HET_HIEU_LUC` \| `SUA_DOI_BO_SUNG` \| `CHUA_CO_HIEU_LUC` \| `BI_THAY_THE`. Chưa ai ghi trạng thái thì backend tính từ ngày hiệu lực/hết hiệu lực tại hôm nay; `CHUA_XAC_DINH` = thiếu ngày hiệu lực.
- Trạng thái chất lượng OCR và chuyên gia duyệt của nguồn được lưu trong DB nhưng **chưa trả qua API**.

### 3.11 Nguyên văn đoạn luật – `GET /sources/{source_id}` → 200 `SourceDetail`

Giống `SourceHit`, thêm `content` (nguyên văn đầy đủ), `article_title`, `issuer`. Không có → 404.

### 3.12 Sức khỏe – `GET /health` → 200 (không cần token)

```json
{ "status": "ok", "database": true, "ai_enabled": true, "version": "0.1.0" }
```
DB lỗi → `"status": "degraded", "database": false`. `ai_enabled` = server đã cấu hình model và `RESEARCH_AI_ENABLED=true` (không gọi thử model); `false` thì mọi lượt sẽ là hỏi lại / từ chối.

### 3.13 Phê duyệt – `POST /matters/{id}/history/{history_id}/review` → 200 `HistoryItem`

Body `{"decision": "approved" | "rejected", "note": "..."}`; từ chối bắt buộc có `note`. Chỉ người có vai trò `reviewer` **và** được phân công hồ sơ (thiếu vai trò → 403, chưa được phân công → 404). `admin` muốn duyệt phải được quản trị khác cấp thêm `reviewer`. Chỉ duyệt được lượt `review_status = "under_review"` (đã gửi ở mục 3.22); bản nháp chưa gửi → 409 `"Bản nháp chưa được chuyên viên gửi thẩm định"`, đã thẩm định / có bản mới → 409. Trả lượt tra cứu với `review_status`, `reviewed_by`, `reviewed_at`, `review_note`; file Word đổi nhãn theo. Frontend chỉ bật nút khi `GET /me` trả `can_review: true`.

**Không tự duyệt (SCRUM-55):** người đã soạn, sửa hoặc gửi thẩm định bất kỳ phiên bản nào của lượt này bấm duyệt → 403 `"Không được tự phê duyệt bản do chính mình soạn, sửa hoặc gửi…"`. Frontend nên ẩn nút khi `item.actor === me.user_id` hoặc `item.submitted_by === me.user_id`. Lượt đã `superseded` (có bản mới hơn) → 409.

### 3.14 Xuất JSON / CSV – `GET /matters/{id}/export` → 200 file `.json` / `.csv`

`{"format": "vntax-matter-export/1", "exported_by", "exported_at", "history_total", "history_truncated", "matter": Matter, "history": HistoryItem[]}`. Tối đa 1.000 lượt, mới nhất trước (`history_truncated: true` nếu nhiều hơn). `?format=csv`: bảng lịch sử mở bằng Excel (UTF-8 có BOM; ô bắt đầu bằng `= + - @` được thêm dấu `'` để chặn chèn công thức), audit `matter.export_csv`. Có ghi audit `matter.export_json`. Cần quyền đọc và quyền xuất JSON riêng (`can_export_json`) trên hồ sơ; quyền xuất báo cáo không bao gồm JSON (Q11b). Thiếu → 403, chưa có quyền đọc → 404.

### 3.15 Người dùng – `GET /me` → 200

```json
{ "user_id": "alice", "tenant_id": "thtax", "role": "researcher", "roles": ["researcher"],
  "can_write": true, "can_review": false, "is_admin": false }
```
Một người có thể nhiều vai trò (`roles`); `role` là vai trò đầu tiên, để hiển thị. Hiện menu **Quản trị** khi `is_admin: true`.
`can_write` = được tạo hồ sơ, tra cứu, sửa, gửi thẩm định (chỉ chuyên viên). Quyền tải Word / JSON không nằm ở đây vì cấp theo từng hồ sơ: frontend cứ hiện nút, API trả 403 thì báo "Chưa được cấp quyền xuất".

### 3.16 Đăng nhập – `POST /auth/login` → 200

Body `{"username": "chuyenvien", "password": "..."}`. Trả:
```json
{ "access_token": "eyJzdWIi....abc", "token_type": "bearer", "expires_at": "2026-12-16T02:00:00+00:00",
  "user": { "user_id": "chuyenvien", "tenant_id": "thtax", "role": "researcher", "roles": ["researcher"],
            "can_write": true, "can_review": false, "is_admin": false } }
```
- Sai tên hoặc mật khẩu → 401 `"Sai tên đăng nhập hoặc mật khẩu"` (không nói sai cái nào).
- Frontend lưu `access_token` (sessionStorage), gửi `Authorization: Bearer <access_token>` như token cũ. `user` giống `GET /me`.
- Token hết hạn sau `AUTH_TOKEN_MINUTES` (mặc định 8 giờ); hết hạn / đăng xuất / bị đặt lại mật khẩu / bị khóa → mọi API trả 401 → quay về màn hình đăng nhập. Đổi vai trò có hiệu lực ngay (gọi lại `GET /me` để cập nhật nút).
- Đăng xuất: `POST /auth/logout` (gửi kèm token) → 204, rồi xóa token ở trình duyệt. Mọi token của tài khoản đó (cả ở máy khác) trả 401 từ request sau; ghi nhật ký `auth.logout`. Không có đăng ký: tài khoản do quản trị tạo (mục 3.18). Đăng nhập sai được ghi nhật ký `auth.login_failed`.
- Token cố định `AUTH_TOKENS` vẫn dùng được (test, CI).
- Đăng nhập bằng **Keycloak SSO + MFA** (bắt buộc theo RFP SEC 01): xem 3.26. Hai cách đăng nhập dùng chung mọi API phía sau.

### 3.17 Sửa bản nháp – `POST /matters/{id}/history/{history_id}/revisions` → 201 `HistoryItem`

Body `{"sections": {6 phần như research_result.sections}, "note": "lý do sửa"}` (`note` bắt buộc).
- Tạo **lượt mới**: `answer_version` + 1, `previous_version_id` = lượt cũ, `revision_note`, `actor` = người sửa, `review_status = "draft"` (phải gửi và duyệt lại, kể cả khi bản cũ đã duyệt).
- Lượt cũ giữ nguyên nội dung, chuyển `review_status = "superseded"`; xuất Word bản cũ có nhãn "ĐÃ CÓ PHIÊN BẢN MỚI THAY THẾ".
- Chỉ trích được nguồn mà lượt cũ đã có trong `citations`; muốn thêm căn cứ mới thì tra cứu lại. Mục `authority`/`analysis` bắt buộc có trích dẫn.
- Chỉ chuyên viên (khác → 403); 404 khác tổ chức; 409 hồ sơ lưu trữ / lượt không phải bản nháp có nội dung / **đang chờ thẩm định** / đã có bản mới hơn; 422 sai cấu trúc hoặc trích nguồn lạ.

### 3.18 Quản trị tài khoản – chỉ `admin` (khác → 403)

- `GET /admin/users` → `AdminUser[]`, chỉ tài khoản cùng tổ chức. Không bao giờ trả mật khẩu.
- `POST /admin/users` body `{"user_id": "nguyenvana", "display_name": "Nguyễn Văn A", "roles": ["researcher"], "password": "mật khẩu tạm ≥ 8 ký tự"}` → 201.
  `user_id` 3–64 ký tự `a-z 0-9 . _ -`. Trùng tên → 409. Vai trò lạ / rỗng → 422.
- `PATCH /admin/users/{user_id}` body gồm trường nào muốn đổi: `display_name`, `roles`, `is_active` (`false` = khóa, `true` = mở khóa), `password` (đặt lại).
  Có hiệu lực ngay: khóa / đặt lại mật khẩu → token đang dùng của người đó 401. Quản trị tự khóa mình hoặc tự đổi vai trò của mình (kể cả tự thêm `reviewer`) → 409, nhờ quản trị khác. Tổ chức khác → 404.
- Không có xóa tài khoản: dùng khóa, để nhật ký vẫn còn tên người làm.

### 3.19 Cấp quyền hồ sơ / phân công thẩm định – chỉ `admin`

- `GET /admin/matters/{id}/access` → `MatterAccess[]` (người được cấp, không gồm người tạo hồ sơ).
- `PUT /admin/matters/{id}/access/{user_id}` → 200 `MatterAccess`. Body (không bắt buộc) `{"can_export": true, "can_export_json": false}`: quyền đọc, xuất báo cáo, xuất JSON tách riêng (Q15). Cấp mới mà bỏ trống → chỉ có quyền đọc. Cấp lại để đổi cờ, trường bỏ trống giữ nguyên; log `access.grant` ghi `before` / `after`. Tài khoản không có → 404. Tự cấp cho mình → 409.
- Quản trị được cấp quyền đọc / xuất cho quản trị khác (KT17, KT21), nhưng vẫn không sửa hay duyệt được nếu thiếu vai trò `researcher` / `reviewer`.
- Thu hồi riêng quyền xuất: `PUT` với `{"can_export": false}` (vẫn đọc được). Thu hồi hết: `DELETE`.
- `DELETE /admin/matters/{id}/access/{user_id}` → 204; người đó mất quyền ngay. Chưa được cấp → 404.
- Phân công thẩm định = cấp quyền hồ sơ cho người có vai trò `reviewer`.

### 3.20 Nhật ký hoạt động – `GET /audit` → 200 `AuditEntry[]` (RFP SEC 04)

- `admin`: chỉ **nhật ký quản trị** của tổ chức (`auth.*`, `user.*`, `access.*`, `matter.legal_hold`, `matter.purge`), không thấy nhật ký nghiệp vụ. `auditor`: **bắt buộc** `matter_id` của hồ sơ được cấp quyền (thiếu → 403, chưa được cấp → 404). Vai trò khác → 403.
- Tham số: `matter_id` (log của hồ sơ và mọi lượt tra cứu trong đó), `action`, `actor`, `limit` (1–200, mặc định 50), `offset`. Mới nhất trước, tổng số ở header `X-Total-Count`.
- Các `action` đang ghi: `auth.login`, `auth.login_failed`, `auth.logout`, `matter.view`, `history.view` (ai đã xem hồ sơ / lịch sử), `user.create`, `user.update` (`detail.roles.before/after`, `detail.is_active`, `detail.password_reset`), `access.grant`, `access.revoke`, `matter.create`, `matter.update`, `matter.archive`, `history.create` (`detail.source_ids`: mã đoạn luật được truy hồi và trích dẫn), `research.guardrail`, `history.submit`, `history.withdraw`, `history.review`, `history.revise`, `history.export_docx`, `history.export_pdf` (kèm phiên bản, trạng thái duyệt, kênh, người nhận), `matter.export_json`, `matter.export_csv`, `matter.search_saved`, `matter.search_deleted`, `document.upload`, `document.download`, `document.search`, `document.delete`, `history.note_added`, `history.note_deleted`, `matter.legal_hold`, `matter.purge`, `access.denied` (mọi lần bị 403). Không bao giờ ghi mật khẩu.
- Mỗi dòng có `hash` (SHA-256 nối với dòng trước). `GET /audit/verify` (quản trị, kiểm toán) trả `{"ok": true, "checked": 120, "broken_at": null, "reason": null}`; nếu có dòng bị sửa hoặc xóa giữa chuỗi → `ok: false`, `broken_at` = id dòng hỏng đầu tiên.

### 3.21 Bảng quyền 4 vai trò (RFP SEC 01)

| Việc | researcher | reviewer | admin | auditor |
|---|---|---|---|---|
| Thấy danh sách / thông tin hồ sơ | mình tạo + được cấp | được phân công | tất cả trong tổ chức (để phân công) | được cấp |
| Đọc nội dung (lịch sử) | mình tạo + được cấp | được phân công | chỉ khi quản trị khác cấp | được cấp |
| Tạo hồ sơ, tra cứu, sửa bản nháp, gửi thẩm định | ✅ | ❌ 403 | ❌ 403 | ❌ 403 |
| Rút lại bản đã gửi | ✅ (chỉ người đã gửi) | ❌ 403 | ❌ 403 | ❌ 403 |
| Hàng chờ thẩm định (`/reviews/pending`) | ❌ 403 | ✅ | chỉ khi có thêm `reviewer` | ❌ 403 |
| Phê duyệt / từ chối (bản đã gửi) | ❌ 403 | ✅ (trừ bản mình soạn / sửa / gửi) | chỉ khi quản trị khác cấp thêm `reviewer` | ❌ 403 |
| Tải Word nội bộ, xuất PDF chính thức (Q11, Q12) | cấp riêng `can_export` | cấp riêng | cấp riêng | cấp riêng |
| Xuất JSON / CSV (Q11b) | cấp riêng `can_export_json` | cấp riêng | cấp riêng | cấp riêng |
| Lưu tìm kiếm | ✅ | ❌ 403 | ❌ 403 | ❌ 403 |
| Xem, tìm, tải về tài liệu khách hàng | mình tạo + được cấp | được phân công | chỉ khi quản trị khác cấp | được cấp |
| Tải lên tài liệu khách hàng | ✅ | ❌ 403 | ❌ 403 | ❌ 403 |
| Xóa tài liệu khách hàng | ✅ (người tải lên hoặc người tạo hồ sơ) | ❌ 403 | ❌ 403 | ❌ 403 |
| Ghi chú trên lượt tra cứu | ✅ | ✅ | ❌ 403 | ❌ 403 |
| Giữ / xóa hẳn hồ sơ | ❌ | ❌ | ✅ | ❌ |
| Quản trị tài khoản, cấp quyền hồ sơ | ❌ | ❌ | ✅ (không tự nâng quyền, không tự cấp quyền hồ sơ) | ❌ |
| Xem nhật ký | ❌ | ❌ | nhật ký quản trị | nhật ký nghiệp vụ theo hồ sơ được cấp |
| Kiểm tra nhật ký bị sửa (`/audit/verify`) | ❌ | ❌ | ✅ | ✅ |

Người tạo hồ sơ mặc định có cả 2 quyền xuất trên hồ sơ của mình; người khác phải được quản trị cấp (3.19).

### 3.22 Gửi thẩm định – `POST /matters/{id}/history/{history_id}/submit` → 200 `HistoryItem`

Không body. Chuyên viên gửi bản nháp cho người thẩm định: `review_status` `draft` → `under_review`, lưu `submitted_by`, `submitted_at`, ghi nhật ký `history.submit`.
- Đang `under_review` thì **khóa sửa** (`/revisions` → 409) cho tới khi được duyệt, từ chối, hoặc người gửi **rút lại** (3.24). Bị từ chối thì sửa ra bản mới rồi gửi lại.
- Không phải chuyên viên → 403; khác tổ chức / chưa được giao / sai hồ sơ → 404; hồ sơ lưu trữ, lượt không phải bản nháp có nội dung, đã gửi, đã thẩm định hoặc có bản mới → 409.
- Frontend: nút **Gửi thẩm định** hiện khi `me.can_write` và `item.review_status === "draft"` và `research_result.status === "draft"`.

### 3.23 Đăng xuất – `POST /auth/logout` → 204

Gửi kèm token đang dùng. Mọi token đăng nhập của tài khoản đó hết hiệu lực ngay (đăng nhập lại để lấy token mới). Token cố định `AUTH_TOKENS` không bị ảnh hưởng. Thiếu / sai token → 401.

### 3.24 Rút lại bản đã gửi – `POST /matters/{id}/history/{history_id}/withdraw` → 200 `HistoryItem`

Không body. Người đã gửi thẩm định rút bản về: `under_review` → `draft` (vẫn là **chính phiên bản đó**), xóa `submitted_by`, `submitted_at`, mở khóa sửa, ghi nhật ký `history.withdraw` mỗi lần (Q07b v1.2).
- Không sửa gì: gửi lại luôn bằng `/submit`, **không** tạo bản sao (KT18). Muốn sửa: `/revisions` tạo V2, V1 giữ trong lịch sử.
- Bản đã thu hồi hoặc đã có V2 thay thế thì người thẩm định duyệt V1 từ màn hình cũ → 409 (KT19).
- Bản không còn chờ thẩm định (đã duyệt, bị từ chối, chưa gửi) hoặc hồ sơ lưu trữ → 409; không phải chuyên viên hoặc không phải người đã gửi → 403; khác tổ chức / chưa được giao → 404.
- Frontend: nút **Rút lại** hiện khi `item.review_status === "under_review"` và `item.submitted_by === me.user_id`.

### 3.25 Hàng chờ thẩm định – `GET /reviews/pending?limit=20&offset=0` → 200 `ReviewQueueItem[]`

Người thẩm định xem các bản đang chờ duyệt trong những hồ sơ mình được giao (hồ sơ chưa lưu trữ), cũ nhất lên đầu. Tổng số ở header `X-Total-Count`, dùng để hiện số trên menu.
- Không có các bản do chính mình soạn hoặc gửi. Bản mà mình chỉ sửa ở phiên bản trước vẫn có thể hiện, bấm duyệt sẽ bị 403.
- Chỉ có thông tin tóm tắt, không có nội dung trả lời. Muốn đọc thì mở `GET /matters/{matter_id}/history` (lượt đọc được ghi nhật ký).
- Không có vai trò `reviewer` → 403.

---

### 3.26 Đăng nhập SSO + MFA (Keycloak)

Đã chạy thật 21/12/2026: đăng nhập `demo-researcher` bằng mật khẩu + mã OTP → `GET /me` 200 đúng vai trò; token bị sửa → 401; đăng xuất backend rồi dùng token cũ → 401.

**Frontend làm theo luồng Authorization Code + PKCE (S256):**

| Mục | Giá trị (máy local, Keycloak của Phúc – SCRUM-61/70) |
|---|---|
| Keycloak | `http://localhost:8080/realms/thtax` |
| Đăng nhập | chuyển trình duyệt tới `{Keycloak}/protocol/openid-connect/auth?client_id=vntax-frontend&redirect_uri=http://localhost:3000/auth/callback&response_type=code&scope=openid&state=...&code_challenge=...&code_challenge_method=S256` |
| Đổi code lấy token | `POST {Keycloak}/protocol/openid-connect/token` (form: `grant_type=authorization_code`, `client_id`, `code`, `redirect_uri`, `code_verifier`) → `access_token`, `id_token`, `refresh_token` |
| Gọi API | `Authorization: Bearer <access_token>` như token đăng nhập thường; ngay sau đó gọi `GET /me` để lấy vai trò |
| Hết hạn | `access_token` sống khoảng 5 phút: dùng `refresh_token` xin token mới, hoặc 401 thì đăng nhập lại |
| Đăng xuất | `POST /auth/logout` (backend chặn mọi token cũ) rồi chuyển tới `{Keycloak}/protocol/openid-connect/logout?client_id=vntax-frontend&id_token_hint=<id_token>` |

- `client_id` là `vntax-frontend` (public, không có secret); redirect và origin được phép: `http://localhost:3000`. Đổi cổng thì nhờ Phúc thêm vào realm.
- Mật khẩu và OTP do Keycloak xử lý, frontend **không** nhận mật khẩu. Lần đầu đăng nhập Keycloak bắt đổi mật khẩu và quét mã OTP.
- Backend kiểm chữ ký RS256, `iss`, `aud = vntax-backend`, hạn dùng; vai trò lấy từ bảng `users` theo `preferred_username`, **không** lấy từ token. Tài khoản chưa có trong DB ứng dụng hoặc bị khóa → 401.
- Tài khoản thử: `demo-researcher`, `demo-reviewer`, `demo-admin`, `demo-auditor` (Phúc tạo trong realm). Cấu hình backend và cách tạo tài khoản: `SSO_MFA.md`.

### 3.27 Lưu tìm kiếm – `/matters/{id}/saved-searches` (RES 08)

- `POST` body `{"name": "VAT máy tính", "query": {"question": "...", "tax_type": "VAT", "tax_period": "2026-03", "research_as_of": "2026-03-15", "doc_type": null}}` → 201. Chỉ chuyên viên có quyền ghi hồ sơ (khác → 403). Câu hỏi được che CCCD / SĐT / email.
- `GET` → danh sách, mới nhất trước (ai đọc được hồ sơ đều xem được). `DELETE .../{search_id}` → 204.
- **Chạy lại:** gửi `{"matter_id": id, ...query}` tới `POST /research`.

### 3.28 Ghi chú – `/matters/{id}/history/{history_id}/notes` (RES 08)

- `POST {"text": "..."}` → 201 (chuyên viên, người thẩm định có quyền đọc hồ sơ; kiểm toán / quản trị → 403). Không đổi nội dung bản đã gửi hay đã duyệt.
- `GET` → ghi chú theo thời gian. `DELETE .../{note_id}` → 204, chỉ người viết (khác → 403).

### 3.29 Giữ và xóa hẳn hồ sơ – chỉ `admin` (DAT 05)

- `PUT /admin/matters/{id}/legal-hold` body `{"hold": true}` → 200 `Matter`.
- `DELETE /admin/matters/{id}` → 200 `{"deleted": {"annotations", "saved_searches", "documents", "access", "history"}}`. Chỉ hồ sơ **đã lưu trữ** và **không bị giữ** (khác → 409). Không hoàn tác được; nhật ký giữ lại, thêm dòng `matter.purge`.
- Tự động: `python -m scripts.apply_retention` (liệt kê hồ sơ lưu trữ quá 24 tháng), thêm `--apply` để xóa.

### 3.30 Nhật ký từ chối quyền và giới hạn lượt tra cứu (SEC 04, OPS 01)

- Mọi 403 của người đã đăng nhập ghi `access.denied` (ai; `detail.request` = `METHOD path` đầy đủ, `resource_id` chỉ giữ 64 ký tự đầu; `detail.reason` = lý do); quản trị xem ở `GET /audit`.
- `POST /research` quá `RESEARCH_QUOTA_PER_HOUR` lượt / giờ / người → 429 kèm `Retry-After`.
- Mỗi lượt tra cứu lưu `provenance` (DAT 03): `request_id`, phiên bản prompt, chính sách guardrails, model (`null` khi AI tắt), phiên bản từng nguồn đã tìm.

### 3.31 Tài liệu khách hàng – `/matters/{id}/documents` (SCRUM-72)

Nằm ở bảng riêng, tách khỏi kho luật: `GET /sources/search` không bao giờ trả ra, và không được dùng làm căn cứ pháp luật.

- **Tải lên** `POST`: `multipart/form-data`, 1 tệp ở trường `file`. PDF hoặc DOCX, tối đa 10 MB / tệp, 50 tệp / hồ sơ. → 201 `MatterDocument`

```ts
const form = new FormData();
form.append("file", file);
await fetch(`${API}/matters/${id}/documents`, { method: "POST", headers: { Authorization: `Bearer ${token}` }, body: form });
// KHÔNG tự đặt Content-Type, trình duyệt tự thêm boundary
```

- `has_text: false` = PDF scan chưa có lớp chữ: lưu và tải về được, nhưng chưa tìm được bên trong. Giao diện nên ghi "Bản scan, chưa đọc được chữ".
- **Danh sách** `GET` → mới nhất trước. **Tải về** `GET .../{document_id}` → tệp gốc (cần header `Authorization` nên dùng `fetch` rồi tạo blob, không dùng thẻ `<a href>`).
- **Tìm** `GET .../search?q=doanh thu&limit=5` → `[{"document_id", "filename", "text"}]`, `limit` 1–20.
- **Xóa** `DELETE .../{document_id}` → 204, xóa hẳn tệp và chữ đã trích, không hoàn tác được. Chỉ người tải lên hoặc người tạo hồ sơ (khác → 403).

| Mã | Khi nào |
|---|---|
| 403 | Không phải chuyên viên mà tải lên / xóa |
| 404 | Hồ sơ chưa được giao, thuộc tổ chức khác, hoặc tài liệu không thuộc hồ sơ này |
| 409 | Hồ sơ đã lưu trữ, đủ 50 tệp, hoặc xóa khi hồ sơ đang bị giữ theo yêu cầu pháp lý |
| 411 / 413 | Thiếu `Content-Length` / quá 10 MB |
| 415 | Không phải PDF, DOCX |
| 422 | Tệp rỗng, hỏng, đổi đuôi, có mật khẩu, có macro hoặc quá dài (500 trang / 1 triệu ký tự) |

**Cho AI (An, Thanh):** `document_service.search(db, user, matter, q, limit)` trả đoạn chữ của đúng hồ sơ, `matter` phải lấy qua `_get_or_404` / `_get_writable_or_error` để đã kiểm quyền. Chữ trong tệp là **dữ kiện của khách và là dữ liệu chưa tin cậy**: đưa vào phần dữ kiện, không đưa vào phần căn cứ, che dữ liệu cá nhân trước khi gửi model. `POST /research` **chưa** tự gửi tài liệu cho model.

## 4. Kiểu TypeScript

```ts
export type TaxType = "VAT" | "CIT" | "PIT";
export type ResearchStatus = "draft" | "clarify" | "abstain";
export type SectionName = "issue" | "facts" | "authority" | "analysis" | "limitations" | "next_steps";

export interface Matter {
  id: string; tenant_id: string; title: string; client_name: string;
  description: string | null; tax_types: TaxType[]; tax_period: string | null;
  allowed_recipients: string[]; legal_hold: boolean;
  status: "active" | "archived"; created_by: string; created_at: string; updated_at: string;
}
export interface MatterDetail extends Matter { can_export: boolean; can_export_json: boolean; }
export interface MatterDocument { id: string; matter_id: string; filename: string; kind: "pdf" | "docx"; size: number;
  sha256: string; has_text: boolean; uploaded_by: string; created_at: string; }
export interface DocumentHit { document_id: string; filename: string; text: string; }
export interface MatterList { items: Matter[]; total: number; limit: number; offset: number; }
export type Role = "researcher" | "reviewer" | "admin" | "auditor";
export interface Me { user_id: string; tenant_id: string; role: Role; roles: Role[];
  can_write: boolean; can_review: boolean; is_admin: boolean; }
export interface AdminUser { user_id: string; tenant_id: string; display_name: string; roles: Role[];
  is_active: boolean; created_at: string; updated_at: string; }
export interface MatterAccess { matter_id: string; user_id: string; granted_by: string;
  can_export: boolean; can_export_json: boolean; created_at: string; }
export interface AuditEntry { id: string; actor: string; action: string; resource_type: string;
  resource_id: string; detail: Record<string, unknown>; created_at: string; hash: string | null; }
export interface MatterCreate {
  title: string; client_name: string; description?: string | null;
  tax_types?: TaxType[]; tax_period?: string | null; allowed_recipients?: string[];
}
export interface LoginResponse { access_token: string; token_type: "bearer"; expires_at: string; user: Me; }
export interface SavedSearch { id: string; matter_id: string; created_by: string; name: string;
  query: { question: string; tax_type?: TaxType | null; tax_period?: string | null;
           research_as_of?: string | null; doc_type?: string | null }; created_at: string; }
export interface Annotation { id: string; history_id: string; author: string; text: string; created_at: string; }
export type MatterUpdate = Partial<MatterCreate>;

export interface Citation {
  source_id: string; title: string | null; legal_identifier: string | null;
  dieu: string | null; khoan: string | null; diem: string | null; url: string | null;
}
export interface SourceHit extends Citation {
  citation_path: string; doc_type: string; hierarchy_level: number; status: string;
  effective_date: string | null; expiry_date: string | null; source_page: number | null;
  version: string | null; snippet: string;
}
export interface SourceDetail extends SourceHit {
  content: string; article_title: string | null; issuer: string | null; version: string;
}

export interface ResearchResult {
  status: ResearchStatus;
  sections: Record<SectionName, { text: string; citation_ids: string[] }[]>;
  clarification_questions: string[];
  warnings: string[];
}
export interface ReviewQueueItem {
  id: string;              // id lượt tra cứu (history_id)
  matter_id: string;
  matter_title: string;
  client_name: string;
  question: string;
  answer_version: number;
  actor: string;           // người soạn
  submitted_by: string | null;
  submitted_at: string | null;
}

export interface HistoryItem {
  id: string; matter_id: string; actor: string; question: string;
  tax_type: TaxType | null; tax_period: string | null; research_as_of: string | null;
  material_facts: string | null; answer: string | null; citations: Citation[]; warnings: string[];
  clarification_scenario: "goods_rate" | "residency" | null; case_facts: Record<string, string> | null;
  research_result: ResearchResult | null;
  provenance: { request_id: string; prompt_version: string; policy_version: string; model: string | null;
                source_snapshot: string[] } | null;   // DAT 03, chỉ /research điền
  review_status: "draft" | "under_review" | "approved" | "rejected" | "superseded" | string; answer_version: number;
  submitted_by: string | null; submitted_at: string | null; reviewed_by: string | null; reviewed_at: string | null;
  review_note: string | null;
  previous_version_id: string | null; revision_note: string | null; created_at: string;
}
export interface ResearchRequest {
  matter_id: string; question: string; tax_type?: TaxType | null; tax_period?: string | null;
  research_as_of?: string | null; material_facts?: string | null; doc_type?: string | null; limit?: number;
  clarification_scenario?: "goods_rate" | "residency" | null; case_facts?: Record<string, string>;
}
export interface ResearchResponse { history: HistoryItem; sources: SourceHit[]; research_result: ResearchResult | null; }
```

---

## 5. Giới hạn hiện tại (để frontend không hiểu nhầm là lỗi)

| Hiện tượng | Lý do | Ai xử lý |
|---|---|---|
| `answer: null`, `research_result.status` là `abstain` (`assessment_unavailable`), 6 phần trống | Máy chạy backend chưa cấu hình AI (`RESEARCH_AI_ENABLED=true`, `RESEARCH_AI_URL/MODEL/API_KEY`, GPT theo SCRUM-54). `GET /health` trả `ai_enabled: false` | Người dựng máy đó (Phúc trên máy chung) |
| Luôn `clarify: missing_context` | Frontend chưa gửi `material_facts` / `case_facts` | Frontend (Phước) |
| Xuất Word lượt `draft` trả 422 "requires a verified PDF page number" | Đoạn luật được trích dẫn thiếu `source_page` | Dữ liệu (Duyên, Thanh) |
| Tra cứu không ra nguồn dù có văn bản | Văn bản chưa gán nhãn sắc thuế (`tax_types` khi nạp) | Dữ liệu (Duyên) |
| Nút Phê duyệt báo 403 | Người đăng nhập không có vai trò `reviewer` | Quản trị cấp thêm `reviewer` |
| Đăng nhập thấy danh sách hồ sơ trống / mở hồ sơ báo 404 | Chưa được cấp quyền hồ sơ | Quản trị cấp quyền (3.19) |
| Token Keycloak bị 401 | Chưa đặt `OIDC_ISSUER`, chưa tạo tài khoản cùng tên trong DB ứng dụng (xem `SSO_MFA.md`), hoặc token đã hết hạn (~5 phút) | Phúc (cấu hình), quản trị (tài khoản), frontend (refresh token) |
| Nút xuất PDF trả 409 | Bản chưa duyệt chỉ tải Word nội bộ (Q11 v1.2) | Frontend ẩn nút PDF khi chưa `approved` |
| `POST /research` trả 429 | Hết `RESEARCH_QUOTA_PER_HOUR` lượt / giờ của người đó (mặc định 60), header `Retry-After` | Chờ hoặc tăng cấu hình |
| Xuất PDF trả 503 | Máy chạy backend chưa cài LibreOffice (chạy ngoài Docker) | Tải Word, hoặc chạy bằng Docker |

## 6. Khi muốn đổi hợp đồng

1. Sửa schema trong `backend/app/schemas` và test trong `backend/tests`.
2. Sửa tài liệu này (bảng, ví dụ, kiểu TypeScript).
3. Báo frontend (Phước) và AI (An, Quân) trong PR. Thêm trường mới thì client cũ vẫn chạy; đổi tên hoặc xóa trường phải thống nhất trước.
