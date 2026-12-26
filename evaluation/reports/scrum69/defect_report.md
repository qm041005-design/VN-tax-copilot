# SCRUM-69 - System Testing Defect Report

## 1. Thông tin kiểm thử baseline SCRUM-60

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

---

## 5. SCRUM-69 - Retest Update (26/12/2026)

- QA: Mai Hoàng Đan.
- Sprint: 6.
- Backend baseline: 86cb2bb.
- Retrieval integration: b9e50e3.
- AI integration: 05ce059.
- Frontend static review: d20bbe7.
- Snapshot: v2.2, 12 documents, 2028 chunks.
- Environment: SQLite, mock/offline AI.
- Official integrated demo: NOT VERIFIED.
- Sections 1-4 preserve the available SCRUM-60 baseline. The retained baseline excerpt ends at section 4.4. Missing historical details were not reconstructed. All six inherited findings are addressed in section 5.

### 5.1. Retest summary

| Defect ID | Severity | Status | Retest result |
|---|---|---|---|
| SCRUM60-RET-01 | High | RETEST_PASS_LOCAL | Q02: 7/7 expected IDs |
| SCRUM60-RET-02 | High | RETEST_PASS_LOCAL | Q27: 1/1 expected ID |
| SCRUM60-DATA-01 | High | PARTIALLY_FIXED | ND181 and TT69 imported; Law 90 gap remains |
| SCRUM60-DATA-02 | High | NEEDS_VERIFICATION | Legal applicability pending |
| SCRUM60-AI-01 | Medium | NEEDS_VERIFICATION | Mock tests only |
| SCRUM60-AI-02 | Medium | NEEDS_VERIFICATION | Real AI pending |

### 5.2. SCRUM60-RET-01

- SCRUM-60 baseline: 2/7, Recall@10 28.57%.
- SCRUM-69 before integration: 1/7, Recall@10 14.29%.
- SCRUM-69 after integration: 7/7, Recall@10 100%.
- All seven expected IDs retrieved within Top 10.
- Legal completeness remains pending.
- Status: RETEST_PASS_LOCAL.
- Retest on official demo is still required.

### 5.3. SCRUM60-RET-02

- Before integration: Recall@10 0%.
- After integration: Recall@10 100%.
- Expected source 48/2024/QH15::D9::K1::Pa retrieved at rank 3.
- Law 90 amendment content remains missing.
- Other tax documents appear in retrieval results.
- Status: RETEST_PASS_LOCAL for expected ID only.
- Legal relevance and amendment coverage require review.

### 5.4. SCRUM60-DATA-01

- ND181/2025 and TT69/2025 imported into local snapshot v2.2.
- Snapshot contains 12 documents and 2028 chunks.
- 1693 chunks have source_page populated.
- 335 chunks have source_page missing.
- Populated page numbers are not independently verified.
- Law 90 amendment content remains missing from indexed sources.
- Status: PARTIALLY_FIXED.
- Retest: verify missing pages, OCR, amendments and demo snapshot.

### 5.5. SCRUM60-DATA-02

- Q02 no longer returns TT26 in the retested Top 10.
- Q24 still returns TT26 sources.
- Q26 returns expired TT78 sources for tax year 2026.
- Q27 includes cross-tax sources and missing page metadata.
- These observations require legal applicability review.
- Expired status alone does not prove incorrect retrieval.
- Status: NEEDS_VERIFICATION.
- Retest: validate article-level applicability and research dates.

### 5.6. SCRUM60-AI-01

- Intent, grounding and guardrail regression tests passed offline.
- AI integration suite: 124 PASS, 0 FAIL.
- Real GPT behavior for Q03, Q04 and Q12 not tested.
- Status: NEEDS_VERIFICATION.
- Retest: verify intent and legal answers using approved live AI.

### 5.7. SCRUM60-AI-02

- Offline dataset: 4 clarify, 26 abstain.
- No real AI answers generated.
- Q24-Q26 require legal and material-facts review.
- Status: NEEDS_VERIFICATION.
- Retest: verify clarify, abstain and draft behavior with real AI.

## 6. Frontend static review findings

Reviewed commit: d20bbe7.

Files:
- frontend/src/services/api.ts
- frontend/src/components/Scrum64Panels.tsx
- frontend/src/app/page.tsx

### 6.1. SCRUM69-FE-01 - Separate export permissions

- Test IDs: KT21-KT24.
- Severity: High.
- Proposed owner: Phước.
- Expected: Admin can manage report and JSON permissions independently.
- Actual: grantMatterAccess sends PUT without separate export flags.
- Evidence: api.ts and AdminPanel.
- Impact: UI cannot fully manage separate export permissions.
- Status: OPEN_STATIC.
- Retest: grant and revoke read/report/JSON independently.

### 6.2. SCRUM69-FE-02 - SSO/MFA integration

- Test ID: KT01.
- Severity: High.
- Proposed owners: Phước / Phúc.
- Expected: Enterprise SSO and MFA authentication.
- Actual: LoginScreen uses username/password and states that Keycloak/MFA is not enabled.
- Evidence: Scrum64Panels.tsx, LoginScreen.
- Status: OPEN_STATIC.
- Retest: login/logout and MFA with all four roles on demo.

### 6.3. SCRUM69-FE-03 - Matter-specific export permissions

- Test IDs: KT21-KT24.
- Severity: High.
- Proposed owners: Phước / Luân.
- Expected: Export availability reflects matter-specific permissions.
- Actual: Export button checks authUser.can_export.
- Evidence: page.tsx, export button.
- Impact: Possible mismatch between UI and backend authorization.
- Status: NEEDS_VERIFICATION.
- Retest: admin/auditor with and without explicit export grants.

### 6.4. SCRUM69-FE-04 - Session state cleanup

- Test IDs: KT01, KT03.
- Severity: Medium.
- Proposed owner: Phước.
- Expected: All previous account data cleared after logout.
- Actual: Workspace logout does not explicitly clear histories and drafts.
- Evidence: page.tsx, workspace logout handler.
- Impact: Potential stale state after account switching.
- Status: NEEDS_VERIFICATION.
- Data leakage has not been reproduced.
- Retest: logout and login as another account in the same browser.

### 6.5. SCRUM69-FE-05 - Revision editor usability

- Test IDs: KT02, KT05.
- Severity: Medium.
- Proposed owner: Phước.
- Expected: User-friendly editing of six report sections.
- Actual: Revision editor requires direct JSON editing.
- Evidence: page.tsx, revision-json textarea.
- Impact: Increased risk of invalid input and poor usability.
- Status: OPEN_STATIC.
- Retest: evaluate editing workflow with business users.

## 7. Evidence

- evidence/acceptance_offline_20261226_132601.json
- evidence/acceptance_offline_20261226_132601.csv
- evidence/acceptance_offline_20261226_144206.json
- evidence/acceptance_offline_20261226_144206.csv
- evidence/scrum69_security_review.xml
- evidence/scrum69_export_audit.xml
- evidence/scrum69_business_data.xml
- evidence/scrum69_independent_acceptance.xml
- evidence/scrum69_latest_retrieval_cors.xml
- evidence/scrum69_ai_integration.xml

Frontend findings are based on static source review at d20bbe7.
Frontend build and runtime tests were not performed.

## 8. Final defect summary

- Total tracked findings: 11.
- High severity: 7.
- Medium severity: 4.
- RETEST_PASS_LOCAL: 2.
- PARTIALLY_FIXED: 1.
- NEEDS_VERIFICATION: 5.
- OPEN_STATIC: 3.
- Officially closed defects: 0.

Severity, defect IDs and proposed owners are QA recommendations.
Jira issue creation and assignment have not been confirmed.

Local retrieval retest does not establish legal correctness.
Official system acceptance remains incomplete.


## 9. Additional retest and integration review - 26/12/2026

### 9.1. SCRUM-63 - Access denied audit fix

- Commit: 3f2b5df.
- Local QA integration: c404a8d.
- Fix: limit audit resource_id to 64 characters and retain request details.
- Retest: 9 PASS, 0 FAIL.
- Environment: SQLite.
- Result: RETEST_PASS_LOCAL.
- PostgreSQL verification remains pending.
- Evidence: evidence/scrum69_audit_retest.xml.

### 9.2. SCRUM-66 - OCR pilot update

- Commit: d427293.
- Retest: 4 PASS, 0 FAIL.
- Duration: 5.64 seconds.
- Source allowlist, attachment resolution, native page mapping,
  NFC normalization and 13 unique sources verified by unit tests.
- OCR review artifacts cover 156 pages from three legal documents.
- Actual OCR execution and legal accuracy were not independently verified.
- Backend ingestion of the updated OCR artifacts remains unverified.
- SCRUM60-DATA-01 remains PARTIALLY_FIXED.
- SCRUM60-DATA-02 remains NEEDS_VERIFICATION.
- Evidence: evidence/scrum69_ocr_retest.xml.

### 9.3. SCRUM-70 - SSO/MFA static review

- Commit: 6bbbdf0.
- Keycloak 26.8.3 and PostgreSQL 16 configuration available.
- Four demo roles and OTP setup instructions documented.
- Configuration uses localhost:8080.
- No verified shared demo URL or integrated runtime evidence.
- Docker runtime unavailable in the local QA environment.
- SCRUM69-FE-02 remains OPEN_STATIC.
- KT01 remains BLOCKED.

### 9.4. Temporary integration review

- Commit: 663ba06.
- Compared against local QA integration c404a8d.
- Backend and AI changes are present.
- Latest SCRUM-68 retrieval changes are not included.
- Snapshot v2.2 is absent from the temporary branch.
- No merge or duplicate retest performed.

### 9.5. Updated defect disposition

- Total tracked findings: 11.
- High: 7.
- Medium: 4.
- RETEST_PASS_LOCAL: 2.
- PARTIALLY_FIXED: 1.
- NEEDS_VERIFICATION: 5.
- OPEN_STATIC: 3.
- CLOSED: 0.

Additional audit and OCR retests are recorded separately
and do not change the existing defect count.

Final system acceptance remains NOT COMPLETED.
