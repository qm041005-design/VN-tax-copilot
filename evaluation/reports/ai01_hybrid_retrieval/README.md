# RFP M AI 01 & RES 02 — Triển khai và đánh giá Hybrid Retrieval + Cross-Encoder Reranking

## 1. Tổng quan kiến trúc đã triển khai

Nhánh `feature/ai01-hybrid-retrieval-reranker` hoàn thiện yêu cầu bắt buộc **RES 02** (*keyword + semantic search, giữ nguyên số hiệu văn bản và con số*) và **M AI 01** (*hybrid retrieval & reranking trên nguồn đã phân quyền, so sánh trực tiếp với tìm kiếm từ khóa*):

1. **Dense Semantic Retriever ([semantic.py](../../../ai_engine/retrieval/semantic.py))**:
   - Dùng `FastEmbed` ONNX cục bộ với model đa ngôn ngữ `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384 chiều, chuẩn hóa L2 rõ ràng), chạy 100% on-premise không gửi dữ liệu ra ngoài (tuân thủ `RFP VN 04`).
   - Hỗ trợ cache đĩa theo mã băm nội dung (`DiskVectorCache`, nạp lại toàn bộ 2.028 đoạn của `snapshot_v2.2.json` trong **0,11 giây**) và nhận sẵn vector từ PostgreSQL `pgvector`.
2. **Legal-Aware Hybrid RRF Retriever ([hybrid.py](../../../ai_engine/retrieval/hybrid.py))**:
   - Kết hợp `BM25Retriever` (từ khóa + legal anchor + phủ điều khoản rộng) với `SemanticRetriever` qua Reciprocal Rank Fusion có trọng số (`rrf_k=15`, `bm25_weight=0.62`, `semantic_weight=0.38`).
   - Khóa cứng tầng cấu trúc pháp lý (`legal_identifier`, `article_number`, `clause_number`, `point_letter`) và bảo toàn chế độ xen kẽ điều khoản trên câu hỏi điều kiện rộng (`SCRUM50-ACC-02` / `Q02`), giúp tìm kiếm ngữ nghĩa không bao giờ phá vỡ tra cứu đúng Điều–Khoản–Điểm.
3. **Reranking Layer ([cross_encoder.py](../../../ai_engine/reranker/cross_encoder.py))**:
   - `FastEmbedCrossEncoderReranker`: dùng `BAAI/bge-reranker-v2-m3-int8` (Multilingual BGE-M3 INT8 ONNX cục bộ), cắt đoạn `max_chars=700`, chấm theo lô `batch_size=4` để tránh tràn RAM CPU, chuẩn hóa min-max logit và cộng nhẹ thứ bậc văn bản (`1 Luật > 2 Nghị định > 3 Thông tư > 4 Công văn`, `RES 04`) trong khi vẫn khóa cứng anchor chính xác.
   - `FeatureReranker`: bộ xếp hạng lại nhẹ không cần tải ONNX (~50–70 ms), dùng làm phương án CPU tốc độ cao hoặc dự phòng.
4. **PostgreSQL `pgvector` & Tích hợp Backend**:
   - Migration [014_chunk_embeddings.sql](../../../backend/migrations/014_chunk_embeddings.sql) tạo bảng riêng `legal_chunk_embeddings` (HNSW cosine index), giữ nguyên 100% cấu trúc bảng `legal_chunks` của nhóm Data.
   - [pgvector_store.py](../../../ai_engine/retrieval/pgvector_store.py) luôn lọc `WHERE chunk_id = ANY(:authorized_chunk_ids)` trước khi tính khoảng cách cosine (tuân thủ `RFP Annex A` về cô lập quyền và hiệu lực trước truy xuất).
   - CLI lập chỉ mục [index_chunk_embeddings.py](../../../backend/scripts/index_chunk_embeddings.py) hỗ trợ cả PostgreSQL `pgvector` và cache đĩa cục bộ `.npz`.
   - Cấu hình opt-in trong [config.py](../../../backend/app/core/config.py) (`RETRIEVAL_MODE=bm25|semantic|hybrid|hybrid_rerank`, mặc định `bm25` giữ tương thích 100% CI/test cũ), tham số `?mode=` trên `GET /api/v1/sources/search`, ghi `retrieval_mode` vào `provenance` của `/api/v1/research`, và **tự động fallback an toàn về BM25 có phân quyền** nếu model semantic/reranker gặp sự cố (tuân thủ `RFP Mục 6`).

---

## 2. Kết quả đối chứng 5 chế độ trên `snapshot_v2.2.json` (12 văn bản, 2.028 đoạn)

Dữ liệu chạy chi tiết tại [results_hybrid_v22.json](./results_hybrid_v22.json). Chạy trên SQLite cô lập nạp chuẩn từ `snapshot_v2.2.json` với `paraphrase-multilingual-MiniLM-L12-v2` + `BAAI/bge-reranker-v2-m3-int8` trên CPU (không GPU).

- **Bộ A — SCRUM-50 (29 câu chuẩn, 38 nhóm căn cứ)** *(nhãn pilot/acceptance hiện có)*
- **Bộ B — PARA24 ([benchmark.json](../../datasets/vietnamese_paraphrase_retrieval/benchmark.json))**: 24 câu hỏi diễn đạt tự nhiên/khẩu ngữ đời thường (8 GTGT, 6 TNDN, 6 TNCN, 4 Hóa đơn điện tử, **không ghi số hiệu hay số Điều**; trạng thái `review_status: draft` nội bộ kỹ thuật, chưa thay thế duyệt độc lập của chuyên gia THTax).
- **Bộ C — SCRUM-60 (30 câu QA của Đan)**.

### 2.1. Bảng tổng hợp so sánh với tìm kiếm từ khóa (`bm25`)

| Chế độ truy xuất | SCRUM-50 R@5 | SCRUM-50 R@10 | SCRUM-50 MRR@10 | PARA24 R@1 | PARA24 R@5 | PARA24 R@10 | PARA24 MRR@10 | SCRUM-60 ID / Điều | Trung vị / P95 (CPU) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`bm25`** (Keyword + Anchor baseline) | **38/38 (100%)** | **38/38 (100%)** | 0,9074 | 9/24 (37,5%) | 16/24 (66,7%) | 18/24 (75,0%) | 0,4997 | 14/14 / 20/22 | 23,8–36,0 ms / 102,7 ms |
| **`semantic`** (MiniLM-L12-v2 only) | 19/38 (50,0%) | 21/38 (55,3%) | 0,4486 | 12/24 (50,0%) | 15/24 (62,5%) | 17/24 (70,8%) | 0,5442 | 2/14 / 10/22 | 42,5–54,0 ms / 128,4 ms |
| **`hybrid`** (BM25 + Semantic RRF) | **38/38 (100%)** | **38/38 (100%)** | **0,9259 (+0,019)** | 10/24 (41,7%) | 16/24 (66,7%) | 18/24 (75,0%) | **0,5476 (+0,048)** | **14/14 / 21/22 (+1)** | **62,8–67,4 ms / 186,0 ms** |
| **`hybrid_feature_rerank`** (Hybrid + Feature) | 37/38 (97,4%) | **38/38 (100%)** | 0,8981 | 11/24 (45,8%) | **17/24 (70,8%)** | 18/24 (75,0%) | **0,5685 (+0,069)** | 14/14 / 20/22 | **47,7–68,5 ms / 176,6 ms** |
| **`hybrid_rerank`** (Hybrid + BGE-M3 INT8) | 37/38 (97,4%) | **38/38 (100%)** | **0,9259 (+0,019)** | **13/24 (54,2%, +16,7%)** | **17/24 (70,8%)** | 18/24 (75,0%) | **0,6102 (+0,111)** | 14/14 / 20/22 | **3,80–4,38 s / 4,77 s** |

### 2.2. Phân rã theo sắc thuế (`AT 03` / `EVAL 05`)

| Sắc thuế / Nhóm | SCRUM-50 R@10 (`bm25` / `hybrid` / `hybrid_rerank`) | PARA24 R@5 (`bm25` → `hybrid` → `hybrid_rerank`) | PARA24 R@10 (`bm25` / `hybrid` / `hybrid_rerank`) |
|---|---|---|---|
| **VAT (GTGT)** | 16/16 (100%) / 16/16 / 16/16 | 50,0% → 37,5% → 50,0% | 5/8 (62,5%) / 5/8 / 5/8 |
| **CIT (TNDN)** | 9/9 (100%) / 9/9 / 9/9 | 66,7% → **83,3%** → **83,3%** | 5/6 (83,3%) / 5/6 / 5/6 |
| **PIT (TNCN)** | 13/13 (100%) / 13/13 / 13/13 | 66,7% → 66,7% → 66,7% | 4/6 (66,7%) / 4/6 / 4/6 |
| **E-INVOICE** | — | 100% → 100% → 100% | 4/4 (100%) / 4/4 / 4/4 |

### 2.3. Nhận xét định tính & các ca cải thiện rõ rệt
1. **Tại sao cần Hybrid thay vì chỉ dùng Semantic hoặc chỉ dùng BM25**:
   - Chỉ dùng `semantic` bị rơi nặng ở các câu tra số hiệu/Điều–Khoản–Điểm (`SCRUM-50` tụt còn `21/38 = 55,3%`, `SCRUM-60` chỉ còn `2/14` ID chính xác).
   - Chỉ dùng `bm25` bị yếu ở các câu diễn đạt đời thường hoặc đoạn có lỗi dấu OCR trong snapshot (`PARA24` `R@1` chỉ đạt `9/24 = 37,5%`, `MRR = 0,4997`).
   - Kết hợp **`hybrid` (BM25 + Semantic RRF)** giữ trọn **38/38 (100%)** cả Top-5 và Top-10 trên SCRUM-50, tăng MRR từ `0,9074 → 0,9259`, cải thiện thêm `Q26` trên SCRUM-60 (`20/22 → 21/22`, đưa `67/2025/QH15` lên trên `78/2014/TT-BTC`), chỉ tốn **~65 ms**.
   - Bật thêm **`hybrid_rerank` (`BAAI/bge-reranker-v2-m3-int8`)** đẩy mạnh độ chính xác hạng #1 trên câu hỏi tự nhiên (**`R@1` tăng từ `37,5% → 54,2%`**, **`MRR@10` tăng `+0,111`** lên `0,6102`), điển hình trên các đoạn có lỗi dấu OCR:
     - `PARA-CIT-02` (lỗi OCR `tông` thay vì `tổng` trong Luật 67): hạng `#7 → #2 (hybrid) → #1 (BGE-M3)`.
     - `PARA-PIT-05` (lỗi OCR `chuyên nhượng`, `bang giá` trong Luật 109): hạng `#3 → #2 → #1`.
     - `PARA-INV-03` (lỗi OCR `người ban` trong NĐ 123): hạng `#3 → #2 → #1`.
     - `PARA-VAT-08` (*"Shopee TikTok có thanh toán tích hợp"*): hạng `#2 → #1`.
     - `Q27` (SCRUM-60, hỏi sửa đổi `90/2025/QH15`): `48/2024/QH15::D9::K1::Pa` lên thẳng **hạng #1**.
   - Độ trễ P95 của `hybrid_rerank` là **4,77 giây** trên CPU thuần (nằm dưới ngưỡng 5 giây phản hồi đầu của `AT 07`; nếu cần tốc độ siêu nhanh <100 ms ở quy mô tải 50 user thì dùng `hybrid` hoặc `hybrid_feature_rerank`, hoặc chạy ONNX trên GPU/CPU nhiều nhân).

---

## 3. Kiểm thử & cách chạy lại

```powershell
# 1. Toàn bộ unit + integration test (395 passed, 0 failed, 1 skipped PG-only)
.venv\Scripts\python.exe -m pytest ai_engine/retrieval tests/guardrails backend/tests data_pipeline/tests -q

# 2. Lập chỉ mục vector vào PostgreSQL pgvector (khi chạy Docker PG)
$env:PYTHONPATH = "."
.venv\Scripts\python.exe -m backend.scripts.index_chunk_embeddings

# 3. Chạy lại benchmark đối chứng 5 chế độ trên snapshot v2.2
.venv\Scripts\python.exe evaluation/reports/ai01_hybrid_retrieval/benchmark_hybrid.py
```
