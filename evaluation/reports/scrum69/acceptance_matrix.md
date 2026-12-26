# SCRUM-69 — SYSTEM ACCEPTANCE MATRIX

## 1. Thông tin chung

- Dự án: VN-Tax-Copilot
- Sprint: 6
- Task: SCRUM-69
- QA: Mai Hoàng Đan
- Phối hợp nghiệm thu: Quân
- Ngày cập nhật: 26/12/2026
- Backend baseline: 86cb2bb; QA integration: b9e50e3 và 05ce059
- AI candidate: 7896eea; tích hợp QA tại 05ce059; kiểm thử mock/offline
- Snapshot kiểm thử local: v2.2 (12 văn bản, 2028 chunks); chưa xác nhận trên demo
- Môi trường: Kiểm thử độc lập trước, nghiệm thu demo sau
- Bản demo tích hợp chính thức: Chờ bàn giao
- Trạng thái: IN PROGRESS

## 2. Tài liệu tham chiếu

- VN-Tax-Copilot_Phan-quyen_v1.2.xlsx
- Sheet Kiểm thử: KT01–KT24
- SCRUM-51-TEST-PLAN.md: AT-01–AT-10
- evidence/scrum60_acceptance_questions.json
- Backend API_CONTRACT.md
- defect_report.md

Ma trận kế thừa SCRUM-60, chờ đối chiếu với sheet Kiểm thử của Excel v1.2 chính thức.

## 3. Phạm vi kiểm thử

- 24 ca kiểm thử phân quyền.
- 10 ca nghiệm thu nghiệp vụ.
- Tổng cộng 34 ca nghiệm thu chính thức.
- 30 câu hỏi AI đề xuất, quản lý riêng.
- Kiểm thử backend, AI, frontend và responsive.
- Kiểm tra trích dẫn, hiệu lực và guardrails.
- Ghi nhận lỗi, severity, evidence và retest.

## 4. Quy ước trạng thái

- PASS: Đáp ứng đầy đủ tiêu chí trong phạm vi đánh giá.
- FAIL: Không đáp ứng tiêu chí đã kiểm thử.
- PARTIAL: Đã xác minh một phần tiêu chí.
- BLOCKED: Thiếu điều kiện kiểm thử.
- NOT TESTED: Chưa kiểm thử.
- PENDING REVIEW: Chờ xác nhận.
- N/A: Không áp dụng.

PASS backend không đồng nghĩa với PASS nghiệm thu toàn hệ thống.

## 5. Kết quả kiểm thử tự động

| Phạm vi | PASS | FAIL | SKIP | Evidence |
|---|---:|---:|---:|---|
| Security và review | 48 | 0 | 0 | scrum69_security_review.xml |
| Export và audit | 12 | 0 | 0 | scrum69_export_audit.xml |
| Business và data | 21 | 0 | 1 | scrum69_business_data.xml |
| Independent acceptance | 8 | 0 | 0 | scrum69_independent_acceptance.xml |
| Retrieval và CORS | 34 | 0 | 0 | scrum69_latest_retrieval_cors.xml |
| AI integration và regression | 124 | 0 | 0 | scrum69_ai_integration.xml |
| Audit and access control retest | 9 | 0 | 0 | evidence/scrum69_audit_retest.xml |
| OCR pilot retest | 4 | 0 | 0 | evidence/scrum69_ocr_retest.xml |
| Tổng lượt kiểm thử | 260 | 0 | 1 | evidence/ |

- Baseline backend: 86cb2bb.
- Retrieval integration: b9e50e3.
- AI integration: 05ce059.
- Frontend static review: d20bbe7.
- Môi trường: Python 3.12, SQLite, mock/offline AI.
- PostgreSQL migration chưa kiểm thử.
- 260 là tổng lượt PASS qua nhiều phiên bản, có test chạy lại.
- Không quy đổi 260 lượt PASS thành 34 ca nghiệm thu chính thức.
- Merge conflict research.py đã được xử lý trên nhánh QA local, giữ provenance và provider telemetry.
- Chưa xác nhận phương án merge trên demo chính thức.

## 6. Ma trận 24 ca phân quyền v1.2

| ID | Quyền | Tình huống và tiêu chí | Backend | Frontend | Final | Evidence / Ghi chú |
|---|---|---|---|---|---|---|
| KT01 | Q01 | SSO, MFA và logout của 4 vai trò; chỉ mở phiên khi đủ hai bước; phiên cũ không dùng lại được | PARTIAL | NOT TESTED | BLOCKED | SSO JWT va logout tests PASS; MFA thuc te chua test. |
| KT02 | Q02–Q07 | Tạo hồ sơ, hỏi, xem nguồn, sửa nháp, gửi duyệt; lưu đúng phiên bản và khóa sửa khi chờ duyệt | PARTIAL | NOT TESTED | PARTIAL | Matter, research, revision va submit tests; chua test full flow. |
| KT03 | Q03, Q19 | Hai chuyên viên cùng tenant có hồ sơ khác nhau; không lộ danh sách, lịch sử, trích dẫn và dữ liệu API | PARTIAL | NOT TESTED | PARTIAL | Security review va workspace isolation tests. |
| KT04 | Q03, Q19 | Reviewer trước khi được giao không đọc hoặc duyệt được; sau phân công đọc đúng hồ sơ | PARTIAL | NOT TESTED | PARTIAL | Reviewer access va review permission tests. |
| KT05 | Q08 | Từ chối kèm lý do, chỉnh sửa và gửi lại; giữ bản bị từ chối và bản mới chờ duyệt riêng | PARTIAL | NOT TESTED | PARTIAL | Reject, revision va version preservation tests. |
| KT06 | Q09–Q10 | Người soạn có quyền reviewer thử tự duyệt; UI và API chặn, chờ người độc lập duyệt | PARTIAL | NOT TESTED | PARTIAL | Self-approval, author, editor va submitter restrictions. |
| KT07 | Q09, Q11 | Người độc lập duyệt; chuyên viên và reviewer đủ quyền xuất báo cáo; tệp đúng phiên bản, audit đầy đủ | PARTIAL | NOT TESTED | PARTIAL | Independent approval, Word export va audit tests. |
| KT08 | Q11–Q12 | Đổi dữ kiện, câu trả lời hoặc phiên bản nguồn sau duyệt; mỗi thay đổi cần duyệt lại | PARTIAL | NOT TESTED | PARTIAL | Revision va reapproval tests; source changes chua xac minh day du. |
| KT09 | Q11 | Chặn xuất cho người nhận hoặc kênh ngoài danh sách được phép, kể cả bản đã duyệt | PARTIAL | NOT TESTED | PARTIAL | Recipient, channel restriction va export audit tests. |
| KT10 | Q03, Q13–Q15 | Admin mời nhân viên, phân công; chặn tự cấp quyền, đọc nội dung và duyệt khi chỉ có quyền admin | PARTIAL | NOT TESTED | PARTIAL | Admin account, grant va self-grant restriction tests. |
| KT11 | Q01, Q13 | Khóa tài khoản đang hoạt động; chặn login và phiên cũ; mở khóa cho phép login mới | PARTIAL | NOT TESTED | PARTIAL | Account lock, token invalidation va unlock tests. |
| KT12 | Q15, Q19 | Thu hồi quyền hồ sơ; yêu cầu tiếp theo và liên kết tải cũ bị chặn | PARTIAL | NOT TESTED | PARTIAL | Access revocation va old download URL tests. |
| KT13 | Q03, Q11, Q16–Q18 | Auditor đọc hồ sơ và log đúng phạm vi; chặn sửa, duyệt, xóa log và tải khi thiếu quyền xuất | PARTIAL | NOT TESTED | PARTIAL | Auditor scope, read-only va export permission tests. |
| KT14 | Q16–Q18 | Audit đổi quyền, đọc nguồn, duyệt và xuất; đủ actor, thời điểm, đối tượng, kết quả, phiên bản; che dữ liệu nhạy cảm | PARTIAL | NOT TESTED | PARTIAL | Audit fields, masking, integrity va telemetry tests. |
| KT15 | Q19 | Cả 4 vai trò không truy cập dữ liệu, tệp và log của tenant khác | PARTIAL | NOT TESTED | PARTIAL | Cross-tenant isolation tests; full four-role demo pending. |
| KT16 | Q05 | Cả 4 vai trò đọc luật công khai khi chưa được giao hồ sơ; không kèm dữ liệu khách hàng | PARTIAL | NOT TESTED | PARTIAL | Public source access; full four-role verification pending. |
| KT17 | Q03, Q05b | Chặn trích dẫn hồ sơ trước cấp quyền; sau cấp quyền cả 4 vai trò đọc đúng phạm vi, kể cả admin | PARTIAL | NOT TESTED | PARTIAL | Matter/source access tests; full four-role verification pending. |
| KT18 | Q06, Q07, Q07b | Khóa sửa V1 khi chờ duyệt; thu hồi có log; gửi lại nguyên V1 không tạo bản sao; sửa tạo V2; giữ V1, chỉ V2 chờ duyệt | PARTIAL | NOT TESTED | PARTIAL | Withdraw, resubmit same V1, preserve V1 va create V2 tests PASS. |
| KT19 | Q07b, Q09 | Chặn duyệt V1 đã thu hồi hoặc bị thay thế; reviewer độc lập duyệt V2; chặn thu hồi V2 đã duyệt | PARTIAL | NOT TESTED | PARTIAL | Withdrawn/superseded approval blocked; independent V2 approval tested. |
| KT20 | Q07b | Chặn chuyên viên khác thu hồi yêu cầu đồng nghiệp; bản gốc vẫn chờ duyệt | PASS | NOT TESTED | PARTIAL | Independent test: other researcher withdraw returns 403; original unchanged. |
| KT21 | Q03, Q11 | Cấp quyền đọc và xuất riêng cho admin/auditor; xuất Word/PDF đúng phạm vi, người nhận, kênh và audit | PARTIAL | NOT TESTED | PARTIAL | Admin/auditor export grants tested; approved PDF pending. |
| KT22 | Q11, Q12 | Cả 4 vai trò thiếu quyền đọc hoặc xuất bị chặn; đủ quyền tải nội bộ; nháp/chờ duyệt ghi DỰ THẢO; bản từ chối ghi trạng thái; cảnh báo chân trang; chỉ bản duyệt được xuất chính thức | PARTIAL | NOT TESTED | PARTIAL | Four-role export permission, draft label va PDF gate tests. |
| KT23 | Q11, Q11b | Quyền JSON riêng; chặn trước cấp quyền, cho phép sau cấp, ghi log; thu hồi JSON vẫn giữ quyền xuất báo cáo | PARTIAL | NOT TESTED | PARTIAL | Independent JSON grant/revoke tests; report permission preserved. |
| KT24 | Q11, Q15 | Thu hồi riêng quyền xuất của admin/auditor; vẫn đọc hồ sơ nhưng không tải qua UI, API hoặc liên kết cũ | PARTIAL | NOT TESTED | PARTIAL | Admin/auditor export revoke; read retained; old URL blocked. |

### 6.1. Tổng hợp phạm vi backend

- Tổng số ca phân quyền: 24.
- PASS: 1 (KT20).
- PARTIAL: 23.
- FAIL: 0.
- NOT TESTED: 0.
- Frontend runtime: 24/24 NOT TESTED.
- Kết quả chỉ áp dụng cho phạm vi kiểm thử độc lập.

## 7. Ma trận 10 ca nghiệm thu nghiệp vụ

| ID | Nội dung | Backend | Frontend | Mock AI | Real AI | Final | Evidence / Ghi chú |
|---|---|---|---|---|---|---|---|
| AT-01 | Tạo hồ sơ khách hàng | PASS | NOT TESTED | N/A | N/A | PARTIAL | Matter creation tests. |
| AT-02 | Chỉnh sửa hồ sơ | PARTIAL | NOT TESTED | N/A | N/A | PARTIAL | Workspace update tests. |
| AT-03 | Phân quyền hồ sơ và lịch sử | PARTIAL | NOT TESTED | NOT TESTED | NOT TESTED | PARTIAL | Matter/history permission tests. |
| AT-04 | Tra cứu pháp luật Q01, Q02 | PARTIAL | NOT TESTED | NOT TESTED | BLOCKED | PARTIAL | Q01/Q02 Recall@10 100%; legal review pending. |
| AT-05 | Bộ lọc sắc thuế, hiệu lực và chuyển tiếp Q03 | PARTIAL | NOT TESTED | NOT TESTED | BLOCKED | PARTIAL | Tax period, applicability va Q03 retrieval tests. |
| AT-06 | Tính chính xác của trích dẫn | PARTIAL | NOT TESTED | PARTIAL | BLOCKED | PARTIAL | Grounding tests PASS; metadata va legal review pending. |
| AT-07 | Thiếu dữ kiện và thiếu căn cứ | PARTIAL | NOT TESTED | PARTIAL | BLOCKED | PARTIAL | Clarify/abstain mock tests PASS. |
| AT-08 | Lưu và mở lại lịch sử | PASS | NOT TESTED | PARTIAL | NOT TESTED | PARTIAL | 30/30 API/history offline; mock history tests. |
| AT-09 | Xuất Word và trạng thái v1.2 | PARTIAL | NOT TESTED | PARTIAL | BLOCKED | PARTIAL | Word export, labels va permissions tested. |
| AT-10 | Nghiệm thu toàn luồng frontend | NOT TESTED | NOT TESTED | NOT TESTED | BLOCKED | BLOCKED | Integrated frontend demo unavailable. |

Chi tiết đầu vào và tiêu chí kế thừa SCRUM-51-TEST-PLAN.md.

AT-05 giữ cả kiểm tra kỹ thuật và chuyển tiếp pháp lý.

AT-07 giữ hai tình huống clarify và abstain.

AT-09 áp dụng bổ sung KT22 của ma trận v1.2.

## 8. Bộ câu hỏi AI

- Sử dụng bộ 30 câu hỏi đề xuất kế thừa SCRUM-60.
- Snapshot local v2.2: 12 văn bản, 2028 chunks.
- 30/30 câu chạy thành công qua API và lịch sử.
- Không có lỗi thực thi API trong lần retest.
- Recall@10 chỉ tính trên 6 câu có nhãn chính xác.

| Chỉ số | Trước tích hợp BM25 | Sau tích hợp BM25 |
|---|---:|---:|
| Macro Recall@10 | 69.05% | 100% |
| Q02 | 14.29% | 100% |
| Q27 | 0% | 100% |
| Metadata PASS | 25 | 26 |
| Metadata REVIEW_REQUIRED | 5 | 4 |
| Abstain | 26 | 26 |
| Clarify | 4 | 4 |

- Retest retrieval thực hiện tại b9e50e3, trước merge AI 05ce059.
- 22 câu cần đánh giá thủ công; 2 câu không áp dụng Recall.
- Recall đạt 100% không chứng minh câu trả lời đúng pháp lý.
- Chưa kiểm thử GPT thật và chưa xác nhận bộ câu hỏi chính thức.
- Luật 90 và metadata trang PDF còn cần bổ sung/xác minh.
- Bộ 30 câu được quản lý riêng, không cộng vào 34 ca nghiệm thu.

Evidence:

- evidence/acceptance_offline_20261226_132601.json
- evidence/acceptance_offline_20261226_132601.csv
- evidence/acceptance_offline_20261226_144206.json
- evidence/acceptance_offline_20261226_144206.csv

## 9. Kiểm thử responsive

| Viewport | Layout | Form | Chat | Citation | History | Status |
|---|---|---|---|---|---|---|
| 1920x1080 | - | - | - | - | - | NOT TESTED |
| 1366x768 | - | - | - | - | - | NOT TESTED |
| 1280x720 | - | - | - | - | - | NOT TESTED |
| 768x1024 | - | - | - | - | - | NOT TESTED |
| 390x844 | - | - | - | - | - | NOT TESTED |

Các viewport là đề xuất của QA.

Chờ frontend tích hợp và môi trường demo để kiểm tra bố cục, điều hướng, thao tác biểu mẫu, chat, nguồn, lịch sử và khả năng xuất báo cáo.

## 10. Blocker và điều kiện cần xác nhận

| ID | Nội dung | Phối hợp | Status |
|---|---|---|---|
| BL-69-01 | Chưa có demo tích hợp chính thức | Quân / Phúc | OPEN |
| BL-69-02 | Snapshot v2.2 đã kiểm thử local; chưa xác nhận trên demo | Duyên / Luân | OPEN |
| BL-69-03 | Chưa xác nhận GPT thật trên demo | An / Luân | OPEN |
| BL-69-04 | Chưa có môi trường kiểm thử SSO/MFA | Phúc / Luân | OPEN |
| BL-69-05 | Thiếu nội dung Luật 90 và 335 đoạn mới chưa xác minh trang PDF | Duyên / Quy | OPEN |
| BL-69-06 | Chờ đối chiếu ma trận Excel v1.2 và bộ câu hỏi | Quân | OPEN |
| BL-69-07 | Đã kiểm tra tĩnh d20bbe7; chưa build và kiểm thử runtime | Phước | OPEN |
| BL-69-08 | BM25 retest local đạt 100% trên 6 câu có nhãn chính xác; chờ demo | Thanh / Luân | OPEN |
| BL-69-09 | Quyền xuất riêng đã kiểm thử backend; PDF chính thức và frontend còn chờ | Luân / Quân | OPEN |

Blocker không mặc định là lỗi phần mềm.

## 11. Defect tracking

| Defect ID | Test ID | Severity đề xuất | Phối hợp | Status | Retest |
|---|---|---|---|---|---|
| SCRUM60-RET-01 | Q02 | High | Thanh | RETEST_PASS_LOCAL | 7/7 expected IDs |
| SCRUM60-RET-02 | Q27 | High | Thanh | RETEST_PASS_LOCAL | Expected ID retrieved |
| SCRUM60-DATA-01 | Q01, Q02, Q27, Q28 | High | Duyên | PARTIALLY_FIXED | Metadata review pending |
| SCRUM60-DATA-02 | Q02, Q27 | High | Duyên / Luân | NEEDS_VERIFICATION | Legal review pending |
| SCRUM60-AI-01 | Q03, Q04, Q12 | Medium | An | NEEDS_VERIFICATION | Real AI pending |
| SCRUM60-AI-02 | Q24-Q26 | Medium | An | NEEDS_VERIFICATION | Real AI pending |
| SCRUM69-FE-01 | KT21-KT24 | High | Phước | OPEN_STATIC | Runtime pending |
| SCRUM69-FE-02 | KT01 | High | Phước / Phúc | OPEN_STATIC | SSO/MFA pending |
| SCRUM69-FE-03 | KT21-KT24 | High | Phước / Luân | NEEDS_VERIFICATION | Runtime pending |
| SCRUM69-FE-04 | KT01, KT03 | Medium | Phước | NEEDS_VERIFICATION | Account switching pending |
| SCRUM69-FE-05 | KT02, KT05 | Medium | Phước | OPEN_STATIC | Usability review pending |

- RETEST_PASS_LOCAL chỉ xác nhận tiêu chí retrieval theo nhãn hiện có.
- Không đồng nghĩa với đóng lỗi pháp lý hoặc nghiệm thu demo.
- Các vấn đề frontend được ghi nhận qua kiểm tra tĩnh, chưa tái hiện runtime.
- Severity và người phối hợp là đề xuất QA.
- Chưa xác nhận đã tạo issue trên Jira.
- Chi tiết lưu tại defect_report.md.

## 12. Tổng hợp nghiệm thu

| Phạm vi | Total | PASS | FAIL | PARTIAL | BLOCKED | NOT TESTED |
|---|---:|---:|---:|---:|---:|---:|
| Phân quyền | 24 | 0 | 0 | 23 | 1 | 0 |
| Nghiệp vụ | 10 | 0 | 0 | 9 | 1 | 0 |
| Tổng | 34 | 0 | 0 | 32 | 2 | 0 |

- Backend: 3 PASS, 30 PARTIAL, 1 NOT TESTED.
- Frontend runtime: 34/34 NOT TESTED.
- Final PARTIAL: 32/34.
- Final BLOCKED: KT01 và AT-10.
- Final PASS: 0/34.
- Chưa đủ điều kiện kết luận nghiệm thu toàn hệ thống.
- Ma trận kế thừa SCRUM-60, chưa đối chiếu Excel chính thức.

## 13. Điều kiện hoàn thành và bàn giao

- [x] Chuẩn bị ma trận kế thừa 34 ca.
- [x] Kiểm thử backend độc lập.
- [x] Kiểm thử bổ sung quyền xuất và version workflow.
- [x] Kiểm thử retrieval và AI guardrails offline.
- [x] Chạy bộ 30 câu hỏi offline.
- [x] Kiểm tra tĩnh frontend.
- [x] Thu thập 15 file evidence.
- [x] Retest retrieval theo expected IDs.
- [ ] Đối chiếu Excel v1.2 chính thức.
- [ ] Xác nhận phiên bản demo tích hợp.
- [ ] Hoàn tất 24 ca phân quyền trên demo.
- [ ] Hoàn tất 10 ca nghiệm thu nghiệp vụ trên demo.
- [ ] Kiểm thử SSO/MFA thực tế.
- [ ] Kiểm thử GPT thật và xác minh pháp lý.
- [ ] Kiểm thử PostgreSQL migration.
- [ ] Kiểm thử PDF chính thức.
- [ ] Kiểm thử frontend và responsive.
- [x] Hoàn thiện defect report và summary report.
- [ ] Xác nhận kết quả với Quân.

## 14. Kết luận

SCRUM-69 đã hoàn thành đợt kiểm thử độc lập và retest local.

- Automated testing: 260 PASS executions, 0 FAIL, 1 collection SKIP.
- Offline API/history: 30/30 successful.
- Retrieval retest: Macro Recall@10 đạt 100% trên 6 câu có nhãn chính xác.
- Evidence: 15 files.
- Final acceptance: 32 PARTIAL, 2 BLOCKED.
- Real AI testing: NOT TESTED.
- Frontend runtime: NOT TESTED.
- Official integrated demo: NOT VERIFIED.
- Final system acceptance: NOT COMPLETED.

Bàn giao kết quả QA độc lập để nhóm tiếp tục tích hợp,
xử lý vấn đề và tổ chức nghiệm thu chính thức.


## 15. Latest branch updates and retest - 26/12/2026

| Component | Commit | QA result |
|---|---|---|
| SCRUM-63 audit fix | 3f2b5df | 9/9 PASS on SQLite |
| SCRUM-66 OCR pilot | d427293 | 4/4 unit tests PASS |
| SCRUM-70 shared demo | 6bbbdf0 | Static review only |
| Temporary integration | 663ba06 | Compared with local QA integration c404a8d |

- Audit retest: access.denied and role-based access control.
- OCR retest: source allowlist, attachment resolution, page mapping, NFC normalization and 13 unique sources.
- OCR evidence does not confirm legal accuracy or backend ingestion.
- SCRUM-70 provides local Keycloak configuration and deployment instructions, but no verified shared demo URL.
- Temporary integration does not include the latest SCRUM-68 retrieval changes.
- Local QA integration retained without merging the temporary branch.
- Latest fetch found no additional commits.

Additional evidence:
- evidence/scrum69_audit_retest.xml
- evidence/scrum69_ocr_retest.xml

Total: 260 PASS executions, 0 FAIL, 1 collection SKIP, 15 evidence files.

The 34 acceptance cases remain unchanged:
32 PARTIAL, 2 BLOCKED, 0 final PASS.

Final system acceptance: NOT COMPLETED.
