# SCRUM-60 — SYSTEM TESTING & RFP COMPLIANCE REPORT

## 1. Thông tin chung

| Thuộc tính | Nội dung |
|---|---|
| Dự án | VN-Tax-Copilot |
| Doanh nghiệp | THTAX |
| Sprint | Sprint 5 |
| Task | SCRUM-60 |
| Nội dung | Kiểm thử toàn hệ thống với AI thật và đánh giá mức độ đáp ứng RFP |
| Người thực hiện | Mai Hoàng Đan |
| Vai trò | QA |
| Phối hợp nghiệp vụ | Quân |
| Ngày báo cáo | 19/12/2026 |
| Trạng thái | IN PROGRESS |
| Loại báo cáo | Interim System Testing Report |

## 2. Mục tiêu

- Thực hiện 10 ca nghiệm thu đã chuẩn bị trong SCRUM-51.
- Phối hợp Quân mở rộng bộ kiểm thử lên ít nhất 30 câu hỏi.
- Kiểm tra câu trả lời AI, trích dẫn, hiệu lực và tình huống thiếu dữ kiện.
- Kiểm tra giao diện trên nhiều kích thước màn hình.
- Kiểm thử phân quyền, lịch sử, phê duyệt và xuất Word.
- Ghi nhận lỗi theo mức độ nghiêm trọng và kiểm thử lại sau khi sửa.
- Kiểm thử đăng nhập, đăng xuất, SSO và MFA.
- Kiểm thử phân quyền 4 vai trò.
- Kiểm thử truy cập trái quyền và tự phê duyệt.
- Kiểm tra nhật ký hoạt động và quyền xuất Word.

## 3. Môi trường kiểm thử

| Thành phần | Giá trị |
|---|---|
| Backend candidate | 61f77e0 |
| AI candidate | 6f38759 |
| AI integration commit | 2044ca3e9469f33fc27ca65ea4de0a59e40b7bb4 |
| Database | Local SQLite |
| Python | 3.12 |
| Snapshot | v2.1-scrum58 |
| Số văn bản pháp lý | 10 |
| Số chunks | 1676 |
| AI mode | OFFLINE_AI_DISABLED |
| Shared demo | PENDING |

Snapshot SHA256:

D100C788D2360059C30FF7A8E2CCFE31C387E796CE8CAFD352603BDAF8B12C6E

Kiểm thử được thực hiện trên môi trường cô lập, không sử dụng dữ liệu khách hàng thực tế.

Bản tích hợp local chưa bao gồm đầy đủ frontend và SCRUM-59 mới nhất.

## 4. Kết quả kiểm thử tự động

### 4.1. Backend

| Bộ kiểm thử | PASS sau retest |
|---|---:|
| Security baseline | 35 |
| Word export baseline | 7 |
| Independent security | 5 |
| Review/export acceptance | 6 |
| Business baseline | 15 |
| Tổng | 68 |

Trong phạm vi 68 test đã chọn:

- 57 test có sẵn trong dự án.
- 11 test bổ sung bởi QA.
- Không còn test FAIL chưa xử lý.

KT18 từng thất bại do lỗi trong script kiểm thử. Sau khi điều chỉnh script, kết quả retest thành công. Đây không phải lỗi sản phẩm đã được xác nhận.

### 4.2. AI integration

| Hạng mục | Kết quả |
|---|---|
| Automated integration tests | 99 PASS |
| Real AI calls | 0 |
| Evidence | ai_integration_baseline.xml |

Phạm vi kiểm thử bao gồm:

- Guardrails.
- Intent classification.
- Grounding và citation validation.
- Provider error handling.
- Response repair.
- Telemetry.
- Tích hợp backend với AI Engine.

Các bài kiểm thử sử dụng môi trường offline hoặc mock, không xác nhận chất lượng câu trả lời của AI thật.

### 4.3. Tổng hợp

Tổng cộng 167 test tự động PASS trên hai candidate khác nhau.

Không diễn giải kết quả này thành 167 ca nghiệm thu hoặc kết quả kiểm thử trên cùng một phiên bản hệ thống.

## 5. Kiểm thử bộ 30 câu hỏi

### 5.1. Dataset

- Dataset ID: SCRUM-60-ACCEPTANCE-30.
- Số câu hỏi: 30.
- Trạng thái: DRAFT – PENDING REVIEW.
- Phạm vi: VAT, CIT, PIT, hiệu lực văn bản, thiếu dữ kiện và guardrails.
- Cần phối hợp Quân rà soát và xác nhận bộ câu hỏi nghiệp vụ.

### 5.2. Kết quả API offline

| Chỉ tiêu | Kết quả |
|---|---:|
| Tổng số câu hỏi | 30 |
| API technical PASS | 30 |
| API technical FAIL | 0 |
| API execution ERROR | 0 |
| History persistence PASS | 30 |
| Source metadata PASS | 30 |
| Clarify | 4 |
| Abstain | 26 |
| Answer | 0 |
| Real AI tested | 0 |

API technical PASS xác nhận các thao tác kỹ thuật được thực hiện thành công trong phạm vi script kiểm thử.

Kết quả không đồng nghĩa với 30 câu trả lời đúng về nghiệp vụ hoặc pháp luật thuế.

### 5.3. Kết quả Recall@10

| Test ID | Recall@10 |
|---|---:|
| Q01 | 100% |
| Q02 | 28.57% |
| Q03 | 100% |
| Q08 | 100% |
| Q16 | 100% |
| Q27 | 0% |
| Macro Recall@10 | 71.43% |

Trong tổng số 30 câu:

- 4 câu đạt Recall@10 100%.
- 1 câu truy xuất được một phần nguồn kỳ vọng.
- 1 câu không truy xuất được nguồn kỳ vọng.
- 22 câu cần rà soát thủ công.
- 2 câu không áp dụng phép tính Recall@10.

Kết quả 71.43% chỉ tính trên 6 câu có nhãn stable ID được script đánh giá.

Không sử dụng kết quả này thay cho benchmark chính thức 250 câu hoặc kết luận mức độ đáp ứng RFP về retrieval.

## 6. Kiểm thử phân quyền và bảo mật

### 6.1. Bốn vai trò

- Researcher – Chuyên viên.
- Reviewer – Người thẩm định.
- Admin – Quản trị viên.
- Auditor – Kiểm toán viên.

### 6.2. Phạm vi đã kiểm thử

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Login nội bộ | TESTED | Đúng/sai thông tin đăng nhập |
| Logout nội bộ | TESTED | Vô hiệu hóa phiên đăng nhập |
| Token validation | TESTED | Token sai, hết hạn, thu hồi |
| Account management | TESTED | Quản lý tài khoản và vai trò |
| Role-based access | PARTIAL | Đã kiểm tra 4 vai trò ở phạm vi API |
| Tenant isolation | PARTIAL | Đã kiểm tra cách ly dữ liệu |
| Matter access | PARTIAL | Cấp và thu hồi quyền |
| Unauthorized access | TESTED | Kiểm tra các yêu cầu API trái quyền |
| Self-approval prevention | TESTED | Chặn tự phê duyệt |
| Review workflow | PARTIAL | Gửi duyệt, từ chối, thu hồi, phiên bản |
| Audit log | PARTIAL | Kiểm tra sự kiện và phạm vi truy cập |
| Word export | PARTIAL | Quyền tải, trạng thái, cảnh báo và audit |
| SSO | BLOCKED | Chờ môi trường triển khai |
| MFA | BLOCKED | Chờ môi trường triển khai |

TESTED thể hiện chức năng đã được kiểm tra trong phạm vi kỹ thuật hiện có, không phải xác nhận đáp ứng toàn bộ tiêu chí nghiệm thu.

### 6.3. Các ca trọng tâm v1.2

**KT18 – Thu hồi và quản lý phiên bản**

- Chặn sửa bản đang chờ duyệt.
- Thu hồi yêu cầu về bản nháp hiện tại.
- Gửi lại V1 không tạo phiên bản mới.
- Tạo V2 thông qua thao tác revision.
- Kiểm tra trạng thái chờ duyệt và audit.

Trạng thái backend: PARTIAL.

Cần xác minh thêm thay đổi nội dung thực tế và việc giữ đầy đủ V1 sau khi tạo V2.

**KT19 – Chặn phê duyệt phiên bản không hợp lệ**

- Chặn duyệt V1 đã thu hồi.
- Chặn duyệt V1 đã bị thay thế.
- Người độc lập phê duyệt V2 thành công.
- Chặn thu hồi V2 sau khi được phê duyệt.

Trạng thái backend: PASS.

Trạng thái nghiệm thu cuối cùng: PARTIAL.

**KT22 – Xuất báo cáo theo trạng thái**

- Kiểm tra quyền truy cập và xuất Word.
- Kiểm tra nhãn trạng thái bản nháp, chờ duyệt và bị từ chối.
- Kiểm tra cảnh báo không gửi khách hàng.
- Kiểm tra báo cáo đã phê duyệt.
- Kiểm tra audit khi xuất báo cáo.

Trạng thái backend: PARTIAL.

Cần kiểm tra thêm toàn bộ tổ hợp quyền của 4 vai trò và cơ chế xuất chính thức.

## 7. Tổng hợp 34 ca nghiệm thu

| Phạm vi | Total | PASS | FAIL | PARTIAL | BLOCKED | NOT TESTED |
|---|---:|---:|---:|---:|---:|---:|
| Phân quyền | 24 | 0 | 0 | 17 | 6 | 1 |
| Nghiệp vụ | 10 | 0 | 0 | 9 | 1 | 0 |
| Tổng | 34 | 0 | 0 | 26 | 7 | 1 |

Đây là trạng thái nghiệm thu sơ bộ dựa trên bằng chứng kiểm thử hiện có.

Chưa xác nhận PASS toàn hệ thống do chưa hoàn tất kiểm thử frontend, Real AI và các chức năng phụ thuộc môi trường tích hợp.

Chi tiết từng ca được lưu tại acceptance_matrix.md.

## 8. Đánh giá mức độ đáp ứng yêu cầu SCRUM-60 và RFP

| Nhóm yêu cầu | Mức độ xác minh | Ghi chú |
|---|---|---|
| Quản lý hồ sơ | PARTIAL | Backend đã kiểm thử |
| Tra cứu pháp luật | PARTIAL | Có dữ liệu và API; còn vấn đề retrieval |
| Trích dẫn nguồn | PARTIAL | Metadata đã kiểm tra; chưa xác nhận nội dung AI thật |
| Hiệu lực văn bản | PARTIAL | Đã kiểm tra bộ lọc cơ bản; cần xác minh thêm metadata |
| Thiếu dữ kiện | PARTIAL | Có guardrail offline |
| Lịch sử nghiên cứu | PARTIAL | 30/30 history persistence PASS |
| Phân quyền | PARTIAL | Đã kiểm tra backend |
| Phê duyệt | PARTIAL | Có kiểm thử workflow và chống tự duyệt |
| Audit | PARTIAL | Đã kiểm tra các sự kiện được chọn |
| Xuất Word | PARTIAL | Đã kiểm tra nội bộ; thiếu xác minh xuất chính thức |
| SSO/MFA | BLOCKED | Chờ triển khai |
| Responsive UI | NOT TESTED | Chờ frontend tích hợp |
| Real AI quality | BLOCKED | Chưa có môi trường AI thật được phê duyệt |

Bảng này đánh giá sơ bộ các nhóm yêu cầu thuộc phạm vi SCRUM-60, không phải ma trận đối chiếu đầy đủ từng điều khoản RFP.

Chưa đủ bằng chứng để xác nhận hệ thống đáp ứng toàn bộ RFP.

## 9. Defect tracking

| Defect ID | Nội dung | Severity đề xuất | Phối hợp đề xuất | Status |
|---|---|---|---|---|
| SCRUM60-RET-01 | Q02 thiếu nguồn kỳ vọng | High | Thanh | OPEN |
| SCRUM60-RET-02 | Q27 không truy xuất được nguồn kỳ vọng | High | Thanh | OPEN |
| SCRUM60-DATA-01 | Thiếu văn bản pháp lý liên quan | High | Duyên | OPEN |
| SCRUM60-DATA-02 | Cần xác minh metadata hiệu lực | High | Duyên / Luân | NEEDS_VERIFICATION |
| SCRUM60-AI-01 | Cần xác minh phân loại ý định | Medium | An | NEEDS_VERIFICATION |
| SCRUM60-AI-02 | Cần xác minh hành vi thiếu dữ kiện | Medium | An | NEEDS_VERIFICATION |

Tổng cộng:

- 3 vấn đề OPEN.
- 3 vấn đề NEEDS_VERIFICATION.
- 6 vấn đề chưa hoàn thành retest.

Severity và người phối hợp là đề xuất của QA.

Chưa xác nhận các vấn đề đã được tạo thành issue trên Jira hoặc đã xác định nguyên nhân gốc.

Chi tiết được lưu tại defect_report.md.

## 10. Blocker

| ID | Nội dung | Phối hợp |
|---|---|---|
| BL-60-01 | Chưa có URL và commit demo chung được xác nhận | Luân / Phúc |
| BL-60-02 | Chưa xác nhận snapshot v2.1 trên demo | Duyên / Luân |
| BL-60-03 | Chưa có môi trường Real AI được phê duyệt | An / Luân / Phúc |
| BL-60-04 | Chưa có SSO/MFA thực tế | Luân / Phúc |
| BL-60-05 | Thiếu văn bản pháp lý liên quan | Duyên / Quân |
| BL-60-06 | Chờ xác nhận bộ 30 câu hỏi nghiệp vụ | Quân |
| BL-60-07 | Chưa xác nhận frontend tích hợp | Phước |
| BL-60-08 | Chưa tích hợp SCRUM-59 mới nhất | Thanh / Luân |
| BL-60-09 | Chưa xác minh quyền xuất riêng và kênh xuất chính thức | Quân / Luân |

Các blocker cần được xác nhận với thành viên phụ trách trước khi tiếp tục nghiệm thu.

## 11. Kế hoạch kiểm thử tiếp theo

### 11.1. Real AI

- Xác nhận môi trường và model được nhóm phê duyệt.
- Phối hợp Quân rà soát bộ 30 câu hỏi.
- Kiểm thử câu trả lời, trích dẫn, hiệu lực và tình huống thiếu dữ kiện.
- Ghi nhận expected, actual, evidence và trạng thái từng câu.
- Không lưu API key hoặc thông tin bí mật trong repository.

### 11.2. Frontend và responsive

Kiểm thử các viewport đề xuất:

- 1920x1080.
- 1366x768.
- 1280x720.
- 768x1024.
- 390x844.

Kiểm tra layout, form, chat, citation, history, review và export.

### 11.3. Bảo mật

- Kiểm thử SSO và MFA.
- Kiểm thử các tổ hợp quyền còn thiếu của 4 vai trò.
- Kiểm thử quyền xuất riêng và thu hồi quyền.
- Kiểm tra audit trên môi trường tích hợp.

### 11.4. Retest

- Xác nhận phiên bản đã sửa lỗi.
- Sử dụng cùng đầu vào và tiêu chí kiểm thử khi phù hợp.
- Lưu bằng chứng trước và sau sửa.
- Cập nhật defect status.
- Thực hiện regression testing đối với chức năng liên quan.

## 12. Danh sách sản phẩm bàn giao

### Automated tests

- backend/tests/test_scrum60_security.py
- backend/tests/test_scrum60_review_export.py

### Dataset và runner

- evaluation/datasets/scrum60_acceptance_questions.json
- evaluation/metrics/scrum60_acceptance_runner.py

### Báo cáo

Thư mục: evaluation/reports/scrum60/

- acceptance_matrix.md
- defect_report.md
- summary_report.md
- acceptance_offline_20261219_185310.json
- acceptance_offline_20261219_185310.csv

### JUnit evidence

- security_baseline.xml
- word_export_baseline.xml
- security_independent.xml
- review_export_acceptance.xml
- kt18_retest.xml
- kt18_retest_v2.xml
- business_baseline.xml
- ai_integration_baseline.xml

Không đưa database local, môi trường Python, API key hoặc snapshot sao chép vào sản phẩm bàn giao QA.

## 13. Kết luận

SCRUM-60 đã hoàn thành phần kiểm thử kỹ thuật độc lập trong phạm vi backend và AI offline hiện có.

Kết quả chính:

- 68 test backend PASS.
- 99 test tích hợp AI offline PASS.
- Chuẩn bị 30 câu hỏi kiểm thử đề xuất.
- 30/30 API technical PASS.
- 30/30 history persistence PASS.
- 34 ca nghiệm thu đã được phân loại trạng thái sơ bộ.
- 6 vấn đề được ghi nhận và phân loại.

Các kết quả trên chưa đủ để xác nhận nghiệm thu toàn hệ thống hoặc đáp ứng toàn bộ RFP.

Cần tiếp tục phối hợp với các thành viên để hoàn thành Real AI, frontend, SSO/MFA, các quyền còn thiếu và retest.

**Backend technical testing:** COMPLETED WITHIN CURRENT SCOPE.

**Offline AI integration testing:** COMPLETED.

**Real AI testing:** BLOCKED.

**Frontend acceptance:** PENDING.

**Defect retest:** PENDING.

**RFP compliance:** NOT FULLY EVALUATED.

**SCRUM-60:** IN PROGRESS.