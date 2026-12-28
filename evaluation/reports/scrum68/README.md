# SCRUM-68 — Tích hợp và đánh giá chất lượng truy xuất trên bộ dữ liệu pháp luật v2.2

## 1. Mốc đồng bộ và môi trường đo

- **Nhánh làm việc**: `feature/scrum-68-retrieval-integration`
- **Các nhánh đã đồng bộ**:
  - Backend mới nhất của Luân (`origin/feature/08-backend-matter-services` @ `86cb2bb`): bổ sung ngoại lệ kỳ tính thuế (`legal_applicability`, SCRUM-63), `date_status`, `exception_notes`, `unresolved_sources`, quota 429 và sửa xử lý `effective_date` cấp đoạn.
  - Bộ dữ liệu pháp luật mới nhất của Duyên (`origin/feature/05-data-legal-registry` @ `846b820`): [snapshot_v2.2.json](../../../data_pipeline/local_data/snapshots/snapshot_v2.2.json) gồm **12 văn bản, 2.028 đoạn**, SHA-256 (LF) `4ac2d7769dfb05e1d448e7951b11dc842d70bd2a24eaaccef5ea6ba6585c8d42`, kèm `legal_metadata` (quan hệ sửa đổi/thay thế và **2 quy tắc `legal_applicability`**: `109/2025/QH15` Khoản 2 Điều 29 áp dụng từ kỳ thuế `2026`; `67/2025/QH15` Khoản 1 Điều 19 áp dụng từ kỳ thuế `2025`).
  - Các tối ưu truy xuất tuần 8 (`feature/scrum-59-retrieval-optimization` @ `8bb0530`): LRU cache cho `BM25Retriever`, mở rộng phủ điều khoản cho câu hỏi nhiều điều kiện/khoản, cơ chế tự chọn `Top-5 / Top-10` (`adaptive`), gộp `question + material_facts` vào `retrieval_query`.
- **Xử lý xung đột 3 tệp (phối hợp Luân & Quân)**:
  - `ai_engine/retrieval/bm25.py`: giữ tối ưu SCRUM-59 và sửa 4 lỗi hồi quy/biên phát hiện khi tích hợp (chi tiết mục 2).
  - `backend/app/services/source_service.py`: hợp nhất `load_search_candidates` có `LegalApplicability` + `tax_year_exception` + `date_status` của Luân với LRU `_RETRIEVER_CACHE`, `hierarchy_level`/`doc_type` trong `_chunks_to_passages` và `limit: int | None = 10` (`None` gọi `recommend_limit`). Giữ nguyên `build_retriever` không cache cho script đo hiệu năng.
  - `backend/app/api/v1/research.py`: giữ toàn bộ luồng SCRUM-63 (`quota`, `exception_notes`, `unresolved_sources`, `provenance`, `guardrail_audit`), đồng thời truyền `retrieval_query = question + material_facts` và `facts=data.material_facts` sang `source_service.search`.
- **Môi trường chạy thực tế**:
  - Do Docker Desktop / PostgreSQL cục bộ chưa khởi động trong phiên chạy, benchmark API được chạy qua `FastAPI TestClient` nối tới **SQLite cô lập nạp nguyên vẹn từ `snapshot_v2.2.json`** bằng chính hàm nạp chuẩn `snapshot_payloads` + `ingest_legal_document` (`12` văn bản, `2.028` đoạn, `2` quy tắc `legal_applicability`).
  - Bộ kiểm thử tự động (`pytest` trên `ai_engine/retrieval`, `tests/guardrails`, `backend/tests`, `data_pipeline/tests`): **387 passed, 0 failed, 1 skipped** (`test_migrations.py` yêu cầu PostgreSQL).

---

## 2. Các điều chỉnh truy xuất trong `ai_engine/retrieval/bm25.py`

1. **Không mở rộng toàn Điều khi truy vấn đã chỉ định Khoản hoặc Điểm**:
   - Sửa `_needs_provision_coverage` và `recommend_limit`: nếu `query_references(query)` đã trích được `clause_number` hoặc `point_letter` (ví dụ `điểm b và điểm c khoản 3 Điều 12b`, `VN-TAX-014`, `SCRUM50-ACC-01`/`Q01`), giữ truy xuất hẹp `Top-5` và không kéo các khoản khác chen vào.
   - Khắc phục triệt để lỗi hồi quy trên `test_point_lists_match_only_the_requested_parent` và giảm 50% ngữ cảnh thừa trên các câu tra đúng 1 điểm như `Q01`.
2. **Loại trừ nhầm cụm danh từ ghép chứa chữ "điểm"**:
   - Sửa `MULTI_PROVISION_QUERY` loại trừ các cụm như `thời điểm`, `đặc điểm`, `quan điểm`, `địa điểm`... để không kích hoạt nhầm trên câu hỏi thời điểm (ví dụ `VN-TAX-021`).
3. **Sửa chọn nhóm Điều ưu tiên theo trọng số thứ hạng và bảo toàn thứ tự khi BM25 chuẩn đã phủ đủ**:
   - Đổi tiêu chí chọn Điều trong `_provision_coverage_hits` từ đếm thô `len(ranks)` sang trọng số nghịch đảo thứ hạng $\sum 1 / \text{rank}^{1.5}$, tránh trường hợp một Điều rất dài (nhiều khoản) lấn át Điều đứng hạng #1–#2 (`VN-TAX-004` trên bộ pilot).
   - Khi BM25 chuẩn đã đưa đủ các khoản của Điều mục tiêu vào `Top-K` (hoặc đưa sẵn 2 khoản khác nhau của Điều mục tiêu vào hạng #1–#2 với câu không phải câu hỏi điều kiện), giữ nguyên thứ tự từ vựng chuẩn (qua 100% kiểm thử khớp ID tuyệt đối `test_bm25_pilot.py`).
4. **Sắp xếp xen kẽ điều kiện nhất quán theo tiền tố (khắc phục lỗi thứ hạng `SCRUM50-ACC-02` ở Top-5)**:
   - Đặt `primary_condition_clause` (Khoản 2 Điều 14 Luật `48/2024/QH15`) lên vị trí đầu tiên của vòng lặp xen kẽ thay vì dồn toàn bộ các điểm của Khoản 2 trước khi sang Khoản 1/3/4.
   - Kết quả trên `SCRUM50-ACC-02`: Top-5 chứa đủ **5/5** căn cứ (`K2::Pa, K1::Pa, K3::P0, K4::P0, K2::Pb`) — nâng Top-5 từ `37/38` lên **38/38 (100%)** — và Top-10 vẫn chứa đủ **7/7** căn cứ của `Q02` (`K1::Pa, K1::Pb, K1::Pđ, K2::Pa, K2::Pb, K3::P0, K4::P0`).
5. **Fallback anchor khi văn bản được nêu tên không có trong snapshot (khắc phục `SCRUM60-RET-02` / `Q27`)**:
   - Khi câu hỏi nêu số hiệu văn bản sửa đổi chưa có trong corpus (như `90/2025/QH15` trong `Q27`), `BM25Retriever.search` nhận diện `matched_identifiers` rỗng và cho phép `anchors` (`Điều 9, Khoản 1, Điểm a`) vẫn được tính điểm trên các văn bản hiện có thay vì tắt toàn bộ `anchor_depth`.
   - Kết quả trên `Q27`: `48/2024/QH15::D9::K1::Pa` nhảy từ **bỏ sót ngoài Top-10** lên **hạng #2** (trong Top-5).

---

## 3. Kết quả benchmark 29 câu hỏi trên dữ liệu tích hợp v2.2

Dữ liệu chạy chi tiết lưu tại [results_v22.json](./results_v22.json) và bảng từng câu tại [case_comparison.csv](./case_comparison.csv). Mỗi cấu hình được làm nóng 1 lượt và đo 3 lượt lặp (87 mẫu thời gian API/cấu hình).

| Cấu hình | Nhóm căn cứ tìm được | Micro Recall | Macro Recall | Phân bổ limit | Token đầu vào 2 bước (27 ca) | Tiết kiệm vs Top-10 | Trung vị API | P95 API |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| **Top-5** | **38/38** | **100,00%** | **100,00%** | 29×5 | 136.250 | **47,28%** | 28,42 ms | 97,93 ms |
| **Top-10** | **38/38** | **100,00%** | **100,00%** | 29×10 | 258.452 | — | 28,90 ms | 75,90 ms |
| **Adaptive (5/10)** | **38/38** | **100,00%** | **100,00%** | **26×5, 3×10** | **152.036** | **41,17%** | **29,09 ms** | **87,78 ms** |

**Nhận xét về cơ chế tự chọn Top-5 / Top-10 (`adaptive`)**:
- So với mốc SCRUM-59 (`Top-5: 37/38`, `Adaptive: 38/38`, 6 câu chọn Top-10), phiên bản SCRUM-68 trên `snapshot_v2.2.json`:
  - Xóa sạch lỗi thứ hạng cuối cùng ở Top-5 (`SCRUM50-ACC-02` `A2-K4-P0` từ hạng 6 lên hạng 4): **0 `ranking_error`, 0 `filtered_out`, 0 `missing_source`** ở cả 3 cấu hình.
  - Tinh gọn hơn số câu phải mở rộng lên Top-10: chỉ **3/29 câu** mở Top-10 (`SCRUM50-ACC-02`, `VN-TAX-004`, `VN-TAX-023`); các câu tra hẹp có `clause_number`/`point_letter` như `SCRUM50-ACC-01` và `VN-TAX-014` hay câu chứa `"thời điểm"` (`VN-TAX-021`) đều tự chọn **Top-5**.
  - **Khuyến nghị tiếp tục dùng `adaptive` (5/10)** làm mặc định cho `/api/v1/research` (giữ `limit=10` mặc định cho `GET /api/v1/sources/search` để tương thích ngược, bật `adaptive=true` khi cần): trên bộ 29 câu, Top-5 đã đạt 38/38, nhưng trên các câu hỏi điều kiện/liệt kê rộng cần >5 đoạn (như `Q02` cần 7 đoạn của Điều 14 Luật 48 hoặc `Q12–Q15, Q19`), `adaptive` tự mở Top-10 giúp đạt đủ 7/7 căn cứ mà vẫn tiết kiệm **41,17%** token đầu vào so với luôn gửi Top-10.

---

## 4. Kiểm tra lọc theo điều khoản, sắc thuế, thời điểm hiệu lực và ngoại lệ kỳ tính thuế

Toàn bộ **16/16 bài kiểm tra** trong `temporal_and_filter_audit` ([results_v22.json](./results_v22.json)) đều **ĐẠT (100%)**:

- **Điều khoản & văn bản mới trong v2.2**:
  - `48/2024/QH15::D9::K1::Pa`: hạng #1 với `adaptive=true` (trả đúng 5 đoạn).
  - `181/2025/NĐ-CP::D26` (chứng từ thanh toán không dùng tiền mặt, kỳ `2025-08`): hạng #1.
  - `69/2025/TT-BTC` (kỳ `2025-08`, 69 đoạn sạch phụ lục trên v2.2): hạng #1.
- **Ranh giới hiệu lực / hết hiệu lực theo sắc thuế**:
  - `VAT`: `219/2013/TT-BTC` bị loại hoàn toàn ở `2025-08` (hết hiệu lực `2025-07-01`), còn xuất hiện ở `2025-06` (khi `48/2024/QH15` chưa có hiệu lực).
  - `CIT`: `78/2014/TT-BTC` và `96/2015/TT-BTC` bị loại hoàn toàn ở `2026-04` (hết hiệu lực `2026-03-12`).
  - `PIT`: `111/2013/TT-BTC` bị loại ở `as_of=2026-07-01` (hết hiệu lực `2026-07-01`), thay bằng `109/2025/QH15`.
- **Ngoại lệ "áp dụng từ kỳ tính thuế năm X" (`SCRUM-63` + `SCRUM-67`)**:
  - `67/2025/QH15` (hiệu lực chung `2025-10-01`, Khoản 1 Điều 19 áp dụng từ kỳ tính thuế TNDN năm `2025`): xuất hiện đúng ở `tax_period=2025-09` và `2025-10`, bị loại ở `tax_period=2024-12` và `as_of=2025-09-15` (không có `tax_period`).
  - `109/2025/QH15` (hiệu lực chung `2026-07-01`, Khoản 2 Điều 29 áp dụng từ kỳ tính thuế `2026` cho tiền lương/kinh doanh của cá nhân cư trú):
    - Xuất hiện ở `tax_period=2026-03` khi câu hỏi/tình tiết là tiền lương cá nhân cư trú; kèm cảnh báo ngoại lệ trong `POST /api/v1/research`.
    - Bị loại đúng ở `tax_period=2026-03` khi là chuyển nhượng bất động sản hoặc `material_facts` nêu **cá nhân không cư trú**, và bị loại ở `tax_period=2025-12`.

---

## 5. Kiểm tra lại các ca sai thứ tự / bỏ sót căn cứ (bộ 30 câu QA SCRUM-60)

Chạy kiểm tra truy xuất `adaptive=true` trên toàn bộ 30 câu bộ nghiệm thu SCRUM-60 của Đan trên `snapshot_v2.2.json`:

- **Khớp chính xác `stable_id`**: **14/14 (100%)**:
  - `Q01` (`48/2024/QH15::D9::K1::Pa`): **hạng #1** (`adaptive=5`).
  - `Q02` (`SCRUM60-RET-01` — 7 căn cứ Điều 14 Luật `48/2024/QH15`): **đủ 7/7** trong `adaptive=10` (các hạng `#1, #2, #3, #4, #5, #6, #10`).
  - `Q03` & `Q16` (`109/2025/QH15::D29::K1, K2`): **hạng #1–#2** (`adaptive=5`).
  - `Q08` (`48/2024/QH15::D14::K1::Pb`): **hạng #1** (`adaptive=5`).
  - `Q27` (`SCRUM60-RET-02` — hỏi sửa đổi `90/2025/QH15` chưa có trong snapshot): **đã khắc phục**, `48/2024/QH15::D9::K1::Pa` lên **hạng #2** trong Top-5 (trước đây bỏ sót ngoài Top-10).
  - `Q28` (`181/2025/NĐ-CP::D26`): đã có dữ liệu trên v2.2, trả đúng `181/2025/NĐ-CP::D26` ở **hạng #1–#3**.
- **Khớp cấp Điều / văn bản**: **20/22** (2 trường hợp chưa đứng trong Top-5 cần ghi nhận phối hợp với Duyên, Luân và An):
  - `Q24` (`MISSING_FACTS`, `VAT`, `tax_period=2025-08`, không nêu số hiệu văn bản): Thông tư `26/2015/TT-BTC` chiếm Top-5 vì trong `snapshot_v2.2.json` văn bản đa sắc thuế này đang để `expiry_date = null` (chưa ghi ngày hết hiệu lực phần GTGT khi `48/2024/QH15` có hiệu lực `2025-07-01`).
  - `Q26` (`MISSING_FACTS`, `CIT`, `tax_period=2026`, không nêu số hiệu văn bản): Thông tư `78/2014/TT-BTC` chiếm Top-5 vì có `expiry_date = 2026-03-12`, vẫn giao với khoảng cả năm `2026-01-01..2026-12-31`.
  - Cả `Q24` và `Q26` đều là câu thiếu dữ kiện trọng yếu (kỳ vọng hệ thống hỏi làm rõ `clarify`), nhưng đây là điểm dữ liệu/xếp hạng đáng lưu ý nếu muốn ưu tiên Luật mới hơn Thông tư cũ khi câu hỏi ngắn không nêu điều khoản.

---

## 6. Đánh giá mức tiêu thụ token khi gọi GPT thật (phối hợp với An)

Dữ liệu chi tiết lưu tại [token_evaluation.json](./token_evaluation.json). Đo trên đúng prompt 2 bước của backend (`ai_engine/guardrails/llm_assessor.py` `PROMPT` + `ai_engine/synthesis/prompt_templates.py` `SYSTEM_PROMPT`) với model cấu hình trong `.env` là **`gpt-5.4-mini`**.

### 6.1. Đếm chính xác input token 2 bước trên toàn bộ 27 câu có căn cứ (OpenAI Input-Token API)

| Cấu hình | Bước 1 — Assessor (tokens) | Bước 2 — Synthesis (tokens) | Tổng 2 bước (tokens) | Trung bình / câu | Tiết kiệm vs Top-10 |
|---|---:|---:|---:|---:|---:|
| **Top-5** | 56.582 | 79.668 | **136.250** | 5.046 | **-47,28%** |
| **Adaptive (5/10)** | 64.475 | 87.561 | **152.036** | 5.631 | **-41,17%** |
| **Top-10** | 117.683 | 140.769 | **258.452** | 9.572 | — |

### 6.2. Gọi trực tiếp `gpt-5.4-mini` (Chat Completions API) trên 3 ca nghiệm thu đại diện

| Ca kiểm thử | Cấu hình (limit) | Prompt tokens (B1+B2) | Completion tokens (B1+B2) | Tổng tokens | Cached tokens | B1 đoạn đủ (`sufficient`) | B2 `status` / số trích dẫn |
|---|---|---:|---:|---:|---:|---:|---|
| `SCRUM50-ACC-01` (hẹp, 1 điểm) | Top-5 / **Adaptive (5)** | 4.575 | 629 | **5.204** | 0 | 1 | `draft` / 1 trích dẫn |
| `SCRUM50-ACC-01` | Top-10 (10) | 6.789 | 782 | 7.571 | 4.224 | 1 | `draft` / 10 trích dẫn |
| `SCRUM50-ACC-02` (rộng, nhiều ĐK) | Top-5 (5) | 4.028 | 1.286 | 5.314 | 0 | 4 | `draft` / 5 trích dẫn |
| `SCRUM50-ACC-02` | Top-10 / **Adaptive (10)** | 7.540 | 1.465 | **9.005** | 3.712 | 3 | `draft` / 6 trích dẫn |
| `SCRUM50-ACC-03` (hiệu lực 109) | Top-5 / **Adaptive (5)** | 4.257 | 1.067 | **5.324** | 0 | 3 | `draft` / 4 trích dẫn |
| `SCRUM50-ACC-03` | Top-10 (10) | 6.563 | 1.113 | 7.676 | 3.968 | 3 | `draft` / 4 trích dẫn |
| **Tổng 3 ca** | **Top-5** | **12.860** | **2.982** | **15.842** | 0 | — | Tiết kiệm **-34,68%** vs Top-10 |
| **Tổng 3 ca** | **Adaptive (5/10)** | **16.372** | **3.161** | **19.533** | 3.712 | — | Tiết kiệm **-19,46%** (mẫu 3 ca), **-41,17%** (27 ca) |
| **Tổng 3 ca** | **Top-10** | **20.892** | **3.360** | **24.252** | 11.904 | — | Mốc đối chiếu |

**Khuyến nghị phối hợp với An (`SCRUM-54`)**:
1. **Dùng `adaptive` (5/10) kết hợp lọc đầu ra Bước 1 -> Bước 2**: Hiện Bước 1 (`assessor`) thường chỉ xác nhận `1–4` đoạn `sufficient=true`. Nếu Bước 2 (`synthesis`) chỉ nhận các đoạn đã được Bước 1 xác nhận thay vì toàn bộ Top-K, lượng input token Bước 2 trên các ca rộng như `ACC-02` sẽ giảm thêm ~30–50% ngoài mức tiết kiệm `41,17%` của `adaptive`.
2. **Giảm nhiễu trích dẫn trên câu hẹp**: Ở `ACC-01`, gửi Top-10 không những tốn thêm `2.367` total tokens (`+45,5%`) mà còn làm model trích dẫn lan sang 10 đoạn thay vì tập trung đúng 1 điểm `D9::K1::Pa` như `Top-5 / Adaptive`.
3. **Tận dụng Prompt Caching của OpenAI**: Ở các lượt gọi liên tiếp cùng `ASSESSOR_PROMPT` và `SYSTEM_PROMPT`, OpenAI tự động cache `1.408–2.560` tokens/request (~42–67% prompt tokens), nên cần giữ cố định phần system prompt ở đầu `messages` và không chèn timestamp động vào system prompt.

---

## 7. Cách tái lập

```powershell
# 1. Chạy bộ kiểm thử truy xuất & ngoại lệ kỳ tính thuế
.venv\Scripts\python.exe -m pytest ai_engine/retrieval/test_bm25.py backend/tests/test_bm25_pilot.py backend/tests/test_scrum68_retrieval.py backend/tests/test_tax_year_exception.py -v

# 2. Chạy lại toàn bộ benchmark v2.2 + kiểm tra hiệu lực + SCRUM-60 + đo token GPT thật
.venv\Scripts\python.exe evaluation/reports/scrum68/benchmark_v22.py --repeats 3 --count-tokens --live-gpt
```
