# SCRUM-69 - System Acceptance Testing Summary

## 1. Thông tin chung

| Thuộc tính | Giá trị |
|---|---|
| Dự án | VN-Tax-Copilot |
| Sprint | Sprint 6 |
| Task | SCRUM-69 |
| QA | Mai Hoàng Đan |
| Ngày bàn giao | 26/12/2026 |
| Phối hợp nghiệm thu | Quân |
| Trạng thái | Independent QA completed |
| Nghiệm thu chính thức | NOT COMPLETED |

## 2. Phiên bản kiểm thử

| Thành phần | Commit |
|---|---|
| Backend baseline | 86cb2bb |
| Data snapshot v2.2 | 846b820 |
| Backend update | b031aaf |
| Retrieval update | 03c375f |
| Retrieval QA integration | b9e50e3 |
| AI update | 7896eea |
| AI QA integration | 05ce059 |
| Frontend static review | d20bbe7 |
| Backend audit fix | 3f2b5df |
| Latest local QA integration | c404a8d |
| OCR pilot update | d427293 |
| Shared demo static review | 6bbbdf0 |
| Temporary integration review | 663ba06 |

Môi trường kiểm thử:

- Python 3.12.
- SQLite.
- Mock/offline AI.
- Snapshot v2.2: 12 văn bản, 2028 chunks.
- QA integration branch: test/scrum69-latest-integration.
- Merge conflict được xử lý trên nhánh QA local.
- Chưa xác nhận merge trên demo chính thức.

## 3. Kết quả kiểm thử tự động

| Test suite | PASS | FAIL | SKIP |
|---|---:|---:|---:|
| Security and review | 48 | 0 | 0 |
| Export and audit | 12 | 0 | 0 |
| Business and data | 21 | 0 | 1 |
| Independent acceptance | 8 | 0 | 0 |
| Retrieval and CORS | 34 | 0 | 0 |
| AI integration | 124 | 0 | 0 |
| Audit and access control retest | 9 | 0 | 0 |
| OCR pilot retest | 4 | 0 | 0 |
| Tổng | 260 | 0 | 1 |

260 là tổng lượt PASS qua nhiều phiên bản kiểm thử,
bao gồm các test được chạy lại.

Một module migration bị skip tại collection do yêu cầu PostgreSQL.

Không quy đổi số lượt PASS thành số ca nghiệm thu chính thức.

## 4. Kết quả ma trận nghiệm thu

| Phạm vi | Total | PASS | FAIL | PARTIAL | BLOCKED |
|---|---:|---:|---:|---:|---:|
| Phân quyền | 24 | 0 | 0 | 23 | 1 |
| Nghiệp vụ | 10 | 0 | 0 | 9 | 1 |
| Tổng | 34 | 0 | 0 | 32 | 2 |

- Backend: 3 PASS, 30 PARTIAL, 1 NOT TESTED.
- Frontend runtime: 34/34 NOT TESTED.
- KT01: BLOCKED do chưa kiểm thử SSO/MFA thực tế.
- AT-10: BLOCKED do chưa có demo tích hợp.
- Ma trận Excel v1.2 chính thức chưa được đối chiếu.
- Trạng thái trên là đánh giá QA đề xuất.

## 5. Kết quả kiểm thử 30 câu hỏi

| Chỉ số | Trước tích hợp | Sau tích hợp |
|---|---:|---:|
| API technical success | 30/30 | 30/30 |
| History persistence | 30/30 | 30/30 |
| API execution errors | 0 | 0 |
| Macro Recall@10 | 69.05% | 100% |
| Q02 Recall@10 | 14.29% | 100% |
| Q27 Recall@10 | 0% | 100% |
| Metadata PASS | 25 | 26 |
| Metadata REVIEW_REQUIRED | 5 | 4 |
| Clarify | 4 | 4 |
| Abstain | 26 | 26 |
| Real AI tested | 0 | 0 |

- Macro Recall@10 tăng 30.95 điểm phần trăm.
- Recall chỉ đánh giá 6 câu có expected IDs chính xác.
- 22 câu cần đánh giá thủ công.
- 2 câu không áp dụng Recall.
- Retest thực hiện tại b9e50e3, trước tích hợp AI 05ce059.
- Kết quả không chứng minh tính chính xác pháp lý.
- Bộ 30 câu chưa được phê duyệt chính thức.

## 6. Kiểm thử bổ sung phân quyền

Đã kiểm thử độc lập các chức năng:

- Thu hồi yêu cầu thẩm định.
- Gửi lại nguyên phiên bản V1.
- Tạo V2 và bảo toàn nội dung V1.
- Chặn chuyên viên khác thu hồi yêu cầu.
- Phân quyền xuất báo cáo cho bốn vai trò.
- Cấp và thu hồi quyền JSON độc lập.
- Thu hồi quyền xuất nhưng vẫn giữ quyền đọc.
- Chặn truy cập qua liên kết tải cũ.
- Nhãn Word dự thảo và điều kiện chặn PDF chưa duyệt.

PDF chính thức sau phê duyệt chưa được kiểm thử đầy đủ.

## 7. Tổng hợp vấn đề

| Trạng thái | Số lượng |
|---|---:|
| RETEST_PASS_LOCAL | 2 |
| PARTIALLY_FIXED | 1 |
| NEEDS_VERIFICATION | 5 |
| OPEN_STATIC | 3 |
| Tổng | 11 |

Severity đề xuất:

- High: 7.
- Medium: 4.

Hai vấn đề retrieval đã đạt tiêu chí expected IDs trên local.

Chưa có lỗi nào được xác nhận đóng chính thức.

Năm vấn đề frontend được ghi nhận qua static review,
không phải kết quả tái hiện lỗi runtime.

## 8. Các điều kiện còn thiếu

| Nội dung | Phối hợp đề xuất |
|---|---|
| Demo tích hợp chính thức | Quân / Phúc |
| Keycloak SSO và MFA thực tế | Phúc / Luân / Phước |
| GPT thật và đánh giá câu trả lời | An / Luân |
| Luật 90 và metadata trang PDF | Duyên / Quy |
| Xác minh hiệu lực pháp lý | Duyên / Luân |
| BM25 trên demo tích hợp | Thanh / Luân |
| Frontend runtime và responsive | Phước |
| PostgreSQL migration | Luân / Phúc |
| PDF chính thức | Luân / Quân |
| Excel v1.2 và bộ câu hỏi chính thức | Quân |

Snapshot local có 335 chunks thiếu source_page.
1693 chunks có source_page nhưng chưa được QA xác minh
độc lập toàn bộ với PDF gốc.

## 9. Tài liệu bàn giao

- acceptance_matrix.md
- defect_report.md
- summary_report.md
- evidence/ (15 files)

Evidence bao gồm:

- 8 JUnit XML reports.
- 2 JSON acceptance results.
- 2 CSV acceptance results.
- 1 acceptance question dataset.
- 1 acceptance runner.
- 1 independent acceptance test script.

## 10. Kết luận và đề xuất

Đã hoàn thành đợt kiểm thử độc lập SCRUM-69 trong phạm vi
backend, retrieval, mock AI và static frontend review.

Kết quả:

- 260 lượt kiểm thử tự động PASS.
- 0 lượt kiểm thử tự động FAIL.
- 1 collection SKIP.
- 30/30 câu hỏi chạy thành công qua API và history.
- Recall@10 đạt 100% trên 6 câu có expected IDs.
- 34 ca nghiệm thu được cập nhật trạng thái.
- 11 vấn đề được theo dõi.
- 15 file evidence được lưu.

Đề xuất bàn giao kết quả QA độc lập cho Quân và nhóm phát triển.

SCRUM-69 chưa đủ điều kiện xác nhận nghiệm thu toàn hệ thống.
Cần tiếp tục kiểm thử trên demo tích hợp sau khi các thành phần
được bàn giao và các blocker được xử lý.

Final system acceptance: NOT COMPLETED.


## 11. Latest retest and integration review

### Backend audit fix - SCRUM-63

- Commit: 3f2b5df.
- Local QA integration: c404a8d.
- Audit and access control: 9/9 PASS.
- SQLite verified; PostgreSQL verification pending.
- Evidence: scrum69_audit_retest.xml.

### OCR pilot update - SCRUM-66

- Commit: d427293.
- OCR pilot unit tests: 4/4 PASS.
- OCR artifacts cover 156 pages from three legal documents.
- Legal accuracy and actual OCR execution not independently verified.
- Updated OCR artifacts have not been verified in backend ingestion.
- Snapshot v2.2 coverage remains unchanged.
- Evidence: scrum69_ocr_retest.xml.

### Shared demo - SCRUM-70

- Commit: 6bbbdf0.
- Keycloak and PostgreSQL configuration reviewed.
- Four demo roles and OTP setup documented.
- Localhost configuration only; no verified shared demo URL.
- SSO/MFA runtime and integrated acceptance remain pending.

### Temporary integration

- Commit: 663ba06.
- Compared against local QA integration c404a8d.
- Latest retrieval changes and snapshot v2.2 are absent.
- Local QA integration retained.
- No additional merge or duplicate test execution.
- Latest fetch found no additional commits.

### Final handover status

- Automated test executions: 260 PASS, 0 FAIL.
- Collection SKIP: 1.
- Evidence files: 15.
- Tracked findings: 11.
- Acceptance cases: 34.
- Final PARTIAL: 32.
- Final BLOCKED: 2.
- Final PASS: 0.
- Independent QA: COMPLETED.
- Official integrated demo: NOT VERIFIED.
- Final system acceptance: NOT COMPLETED.
