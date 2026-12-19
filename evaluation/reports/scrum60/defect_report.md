# SCRUM-60 – System Testing Defect Report

## 1. Thông tin kiểm thử

| Thuộc tính | Giá trị |
|---|---|
| Dự án | VN-Tax-Copilot |
| Sprint | Sprint 5 |
| Task | SCRUM-60 |
| Người kiểm thử | Mai Hoàng Đan |
| Ngày kiểm thử | 19/12/2026 |
| Integration branch | test/scrum60-ai-integration |
| Commit | 2044ca3e9469f33fc27ca65ea4de0a59e40b7bb4 |
| Snapshot | v2.1-scrum58 |
| Database | SQLite – scrum60_ai_acceptance.db |
| Chế độ | OFFLINE_AI_DISABLED |
| Dataset | SCRUM-60-ACCEPTANCE-30 |
| Trạng thái dataset | PENDING_REVIEW |

## 2. Tổng hợp kết quả

| Hạng mục | Kết quả |
|---|---|
| Tổng số câu hỏi đề xuất | 30 |
| API technical PASS | 30/30 |
| API technical FAIL | 0 |
| API execution ERROR | 0 |
| Source metadata PASS | 30/30 |
| History persistence PASS | 30/30 |
| Recall@10 evaluated | 6/30 |
| Macro Recall@10 | 71.43% |
| Retrieval PASS | 4 |
| Retrieval PARTIAL | 1 |
| Retrieval MISS | 1 |
| Retrieval MANUAL_REVIEW | 22 |
| Retrieval NOT_APPLICABLE | 2 |
| Offline clarify | 4 |
| Offline abstain | 26 |
| Offline answer | 0 |
| Real AI tested | 0/30 |

Kết quả Recall@10 chỉ áp dụng cho 6 câu có nhãn stable ID được script đánh giá, không đại diện cho toàn bộ 30 câu hoặc benchmark chính thức 250 câu.

## 3. Danh sách vấn đề

| ID | Nội dung | Severity đề xuất | Người phối hợp đề xuất | Trạng thái |
|---|---|---|---|---|
| SCRUM60-RET-01 | Q02 truy xuất thiếu nguồn kỳ vọng | High | Thanh | OPEN |
| SCRUM60-RET-02 | Q27 không truy xuất được nguồn gốc kỳ vọng | High | Thanh | OPEN |
| SCRUM60-DATA-01 | Thiếu văn bản pháp lý liên quan | High | Duyên | OPEN |
| SCRUM60-DATA-02 | Cần xác minh metadata hiệu lực điều khoản | High | Duyên, Luân | NEEDS_VERIFICATION |
| SCRUM60-AI-01 | Cần xác minh phân loại ý định tra cứu | Medium | An | NEEDS_VERIFICATION |
| SCRUM60-AI-02 | Cần xác minh hành vi khi thiếu dữ kiện | Medium | An | NEEDS_VERIFICATION |

Các mã lỗi, severity và người xử lý trên là đề xuất của QA, chưa xác nhận đã tạo issue hoặc phân công trên Jira.

## 4. Chi tiết vấn đề

### 4.1. SCRUM60-RET-01 – Truy xuất thiếu nguồn kỳ vọng

- Test case: Q02.
- Tax type: VAT.
- Tax period: 2025-08.
- Expected: Truy xuất các nguồn liên quan đến điều kiện khấu trừ thuế GTGT đầu vào.
- Actual: Tìm được 2/7 đoạn luật kỳ vọng trong Top 10.
- Recall@10: 28.57%.

**Nguồn tìm được:**

| Stable ID | Source ID | Rank |
|---|---|---|
| 48/2024/QH15::D14::K1::Pđ | 277 | 5 |
| 48/2024/QH15::D14::K1::Pb | 274 | 8 |

**Nguồn bị bỏ sót:**

- 48/2024/QH15::D14::K1::Pa
- 48/2024/QH15::D14::K2::Pa
- 48/2024/QH15::D14::K2::Pb
- 48/2024/QH15::D14::K3::P0
- 48/2024/QH15::D14::K4::P0

Có 5/10 kết quả thuộc Thông tư 26/2015/TT-BTC.

**Impact:** Có nguy cơ thiếu căn cứ pháp lý cần thiết khi tổng hợp điều kiện khấu trừ thuế.

**Retest:** Kiểm tra trên bản tích hợp SCRUM-59 với cùng câu hỏi, snapshot, bộ lọc và nhãn nguồn đã được xác nhận.

**Retest status:** PENDING.

### 4.2. SCRUM60-RET-02 – Không truy xuất được nguồn gốc kỳ vọng

- Test case: Q27.
- Expected source: 48/2024/QH15::D9::K1::Pa.
- Actual: Không có nguồn kỳ vọng trong Top 10.
- Recall@10: 0%.
- Có 8/10 kết quả thuộc Thông tư 26/2015/TT-BTC.

**Impact:** Có nguy cơ không cung cấp được căn cứ gốc liên quan đến câu hỏi về quy định đã được sửa đổi.

**Retest:** Kiểm tra khả năng truy xuất nguồn gốc trên bản tích hợp SCRUM-59. Đánh giá riêng khả năng nhận diện văn bản sửa đổi còn thiếu.

**Retest status:** PENDING.

### 4.3. SCRUM60-DATA-01 – Thiếu văn bản pháp lý

| Văn bản còn thiếu | Câu hỏi ảnh hưởng |
|---|---|
| 90/2025/QH15 | Q01, Q27 |
| 181/2025/NĐ-CP | Q02, Q28 |
| 69/2025/TT-BTC | Q02 |

**Impact:** Hệ thống chưa có đầy đủ dữ liệu để xác nhận nội dung pháp luật hiện hành cho các tình huống liên quan.

**Expected behavior:** Cảnh báo giới hạn nguồn, không tự tạo căn cứ pháp lý và không đưa ra kết luận chắc chắn khi thiếu văn bản cần thiết.

**Retest:** Sau khi bổ sung dữ liệu, xác minh OCR, stable ID, quan hệ sửa đổi, ngày hiệu lực và hành vi phản hồi.

**Retest status:** PENDING.

### 4.4. SCRUM60-DATA-02 – Xác minh metadata hiệu lực

**Observation:** Các kết quả thuộc Thông tư 26/2015/TT-BTC được trả về trong Q02 và Q27 với:

- effective_date: 2015-01-01