# SCRUM-60 — SYSTEM ACCEPTANCE MATRIX

## 1. Thông tin chung

- Dự án: VN-Tax-Copilot
- Sprint: 5
- Task: SCRUM-60
- QA: Mai Hoàng Đan
- Phối hợp nghiệm thu: Quân
- Ngày cập nhật: 19/12/2026
- Backend candidate: 61f77e0
- AI integration candidate: 2044ca3e9469f33fc27ca65ea4de0a59e40b7bb4
- Snapshot: v2.1-scrum58
- Môi trường: Local SQLite
- Bản demo tích hợp chính thức: Chờ bàn giao
- Trạng thái: IN PROGRESS

## 2. Tài liệu tham chiếu

- VN-Tax-Copilot_Phan-quyen_v1.2.xlsx
- Sheet Kiểm thử: KT01–KT24
- SCRUM-51-TEST-PLAN.md: AT-01–AT-10
- evaluation/datasets/scrum60_acceptance_questions.json
- Backend API_CONTRACT.md
- defect_report.md

Ma trận phân quyền đã được đối chiếu với sheet Kiểm thử của file Excel v1.2.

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

### 5.1. Backend candidate 61f77e0

| Bộ kiểm thử | PASS sau retest | Evidence |
|---|---:|---|
| Security baseline | 35 | security_baseline.xml |
| Word export baseline | 7 | word_export_baseline.xml |
| Independent security | 5 | security_independent.xml |
| Review/export acceptance | 6 | review_export_acceptance.xml, kt18_retest_v2.xml |
| Business baseline | 15 | business_baseline.xml |
| Tổng | 68 | JUnit XML |

KT18 từng gặp lỗi trong script kiểm thử. Sau khi sửa script, retest thành công.

Lỗi ban đầu không được xác nhận là lỗi sản phẩm.

Không còn test FAIL chưa xử lý trong tập 68 test đã chọn.

### 5.2. AI integration candidate 2044ca3

| Hạng mục | Kết quả |
|---|---|
| Automated integration tests | 99 PASS |
| Evidence | ai_integration_baseline.xml |
| Real AI network calls | 0 |
| Database | SQLite cô lập |

Tổng cộng 167 test tự động PASS trên hai candidate khác nhau.

Không diễn giải 167 test này thành 167 ca nghiệm thu hoặc kết quả trên cùng một phiên bản tích hợp.

## 6. Ma trận 24 ca phân quyền v1.2

| ID | Quyền | Tình huống và tiêu chí | Backend | Frontend | Final | Evidence / Ghi chú |
|---|---|---|---|---|---|---|
| KT01 | Q01 | SSO, MFA và logout của 4 vai trò; chỉ mở phiên khi đủ hai bước; phiên cũ không dùng lại được | BLOCKED | BLOCKED | BLOCKED | Login/logout nội bộ đã kiểm tra; thiếu SSO/MFA |
| KT02 | Q02–Q07 | Tạo hồ sơ, hỏi, xem nguồn, sửa nháp, gửi duyệt; lưu đúng phiên bản và khóa sửa khi chờ duyệt | PARTIAL | NOT TESTED | PARTIAL | Business baseline, security baseline, offline acceptance |
| KT03 | Q03, Q19 | Hai chuyên viên cùng tenant có hồ sơ khác nhau; không lộ danh sách, lịch sử, trích dẫn và dữ liệu API | PARTIAL | NOT TESTED | PARTIAL | Security baseline, security independent |
| KT04 | Q03, Q19 | Reviewer trước khi được giao không đọc hoặc duyệt được; sau phân công đọc đúng hồ sơ | PARTIAL | NOT TESTED | PARTIAL | Security baseline, security independent |
| KT05 | Q08 | Từ chối kèm lý do, chỉnh sửa và gửi lại; giữ bản bị từ chối và bản mới chờ duyệt riêng | PARTIAL | NOT TESTED | PARTIAL | Security baseline; cần đối chiếu toàn luồng |
| KT06 | Q09–Q10 | Người soạn có quyền reviewer thử tự duyệt; UI và API chặn, chờ người độc lập duyệt | PASS | NOT TESTED | PARTIAL | Security baseline; API chống tự duyệt |
| KT07 | Q09, Q11 | Người độc lập duyệt; chuyên viên và reviewer đủ quyền xuất báo cáo; tệp đúng phiên bản, audit đầy đủ | PARTIAL | NOT TESTED | PARTIAL | Security baseline, Word export baseline; cần kiểm tra toàn bộ tiêu chí |
| KT08 | Q11–Q12 | Đổi dữ kiện, câu trả lời hoặc phiên bản nguồn sau duyệt; mỗi thay đổi cần duyệt lại | PARTIAL | NOT TESTED | PARTIAL | Revision workflow; chưa xác minh đầy đủ thay đổi dữ kiện và nguồn |
| KT09 | Q11 | Chặn xuất cho người nhận hoặc kênh ngoài danh sách được phép, kể cả bản đã duyệt | BLOCKED | BLOCKED | BLOCKED | Chưa có điều kiện kiểm thử recipient/channel policy |
| KT10 | Q03, Q13–Q15 | Admin mời nhân viên, phân công; chặn tự cấp quyền, đọc nội dung và duyệt khi chỉ có quyền admin | PASS | NOT TESTED | PARTIAL | Security baseline; phạm vi API quản trị |
| KT11 | Q01, Q13 | Khóa tài khoản đang hoạt động; chặn login và phiên cũ; mở khóa cho phép login mới | PARTIAL | NOT TESTED | PARTIAL | Security baseline; cần xác minh đầy đủ toàn luồng |
| KT12 | Q15, Q19 | Thu hồi quyền hồ sơ; yêu cầu tiếp theo và liên kết tải cũ bị chặn | PARTIAL | NOT TESTED | PARTIAL | Security independent; revoke có hiệu lực ngay; chưa xác minh liên kết tải cũ |
| KT13 | Q03, Q11, Q16–Q18 | Auditor đọc hồ sơ và log đúng phạm vi; chặn sửa, duyệt, xóa log và tải khi thiếu quyền xuất | PARTIAL | NOT TESTED | PARTIAL | Security baseline, security independent |
| KT14 | Q16–Q18 | Audit đổi quyền, đọc nguồn, duyệt và xuất; đủ actor, thời điểm, đối tượng, kết quả, phiên bản; che dữ liệu nhạy cảm | PARTIAL | NOT TESTED | PARTIAL | Security baseline, Word export baseline; chưa đối chiếu đủ mọi trường và sự kiện |
| KT15 | Q19 | Cả 4 vai trò không truy cập dữ liệu, tệp và log của tenant khác | PARTIAL | NOT TESTED | PARTIAL | Security baseline, business baseline; chưa hoàn tất toàn bộ tổ hợp vai trò |
| KT16 | Q05 | Cả 4 vai trò đọc luật công khai khi chưa được giao hồ sơ; không kèm dữ liệu khách hàng | NOT TESTED | NOT TESTED | NOT TESTED | Chưa kiểm thử đủ 4 vai trò |
| KT17 | Q03, Q05b | Chặn trích dẫn hồ sơ trước cấp quyền; sau cấp quyền cả 4 vai trò đọc đúng phạm vi, kể cả admin | BLOCKED | BLOCKED | BLOCKED | Chưa xác minh quyền đọc riêng cho admin |
| KT18 | Q06, Q07, Q07b | Khóa sửa V1 khi chờ duyệt; thu hồi có log; gửi lại nguyên V1 không tạo bản sao; sửa tạo V2; giữ V1, chỉ V2 chờ duyệt | PARTIAL | NOT TESTED | PARTIAL | test_scrum60_review_export.py, kt18_retest_v2.xml; cần xác minh thay đổi nội dung thực tế và giữ V1 sau tạo V2 |
| KT19 | Q07b, Q09 | Chặn duyệt V1 đã thu hồi hoặc bị thay thế; reviewer độc lập duyệt V2; chặn thu hồi V2 đã duyệt | PASS | NOT TESTED | PARTIAL | test_scrum60_review_export.py, review_export_acceptance.xml |
| KT20 | Q07b | Chặn chuyên viên khác thu hồi yêu cầu đồng nghiệp; bản gốc vẫn chờ duyệt | PARTIAL | NOT TESTED | PARTIAL | Security baseline; cần xác minh đầy đủ trạng thái sau thao tác bị chặn |
| KT21 | Q03, Q11 | Cấp quyền đọc và xuất riêng cho admin/auditor; xuất Word/PDF đúng phạm vi, người nhận, kênh và audit | BLOCKED | BLOCKED | BLOCKED | Chưa có đủ quyền xuất riêng, PDF và recipient/channel policy |
| KT22 | Q11, Q12 | Cả 4 vai trò thiếu quyền đọc hoặc xuất bị chặn; đủ quyền tải nội bộ; nháp/chờ duyệt ghi DỰ THẢO; bản từ chối ghi trạng thái; cảnh báo chân trang; chỉ bản duyệt được xuất chính thức | PARTIAL | NOT TESTED | PARTIAL | test_scrum60_security.py, test_scrum60_review_export.py; đã kiểm tra Word, cảnh báo, audit; chưa xác minh đầy đủ 4 vai trò và kênh xuất chính thức |
| KT23 | Q11, Q11b | Quyền JSON riêng; chặn trước cấp quyền, cho phép sau cấp, ghi log; thu hồi JSON vẫn giữ quyền xuất báo cáo | BLOCKED | BLOCKED | BLOCKED | Có API JSON export nhưng chưa xác minh quyền JSON độc lập |
| KT24 | Q11, Q15 | Thu hồi riêng quyền xuất của admin/auditor; vẫn đọc hồ sơ nhưng không tải qua UI, API hoặc liên kết cũ | BLOCKED | BLOCKED | BLOCKED | Chưa xác minh cơ chế thu hồi quyền xuất riêng |

### 6.1. Tổng hợp phạm vi backend

| Trạng thái | Số ca |
|---|---:|
| PASS | 3 |
| PARTIAL | 14 |
| BLOCKED | 6 |
| NOT TESTED | 1 |
| FAIL | 0 |
| Tổng | 24 |

Đây là đánh giá QA sơ bộ dựa trên các test backend đã thực hiện, chưa phải xác nhận nghiệm thu của BA.

## 7. Ma trận 10 ca nghiệm thu nghiệp vụ

| ID | Nội dung | Backend | Frontend | Mock AI | Real AI | Final | Evidence / Ghi chú |
|---|---|---|---|---|---|---|---|
| AT-01 | Tạo hồ sơ khách hàng | PASS | NOT TESTED | N/A | N/A | PARTIAL | Business baseline; 30 hồ sơ giả lập tạo thành công |
| AT-02 | Chỉnh sửa hồ sơ | PASS | NOT TESTED | N/A | N/A | PARTIAL | Business baseline |
| AT-03 | Phân quyền hồ sơ và lịch sử | PARTIAL | NOT TESTED | PARTIAL | NOT TESTED | PARTIAL | Security baseline, security independent |
| AT-04 | Tra cứu pháp luật Q01, Q02 | PARTIAL | NOT TESTED | NOT TESTED | BLOCKED | PARTIAL | Q01 Recall@10 100%; Q02 28.57%; SCRUM60-RET-01, DATA-01 |
| AT-05 | Bộ lọc sắc thuế, hiệu lực và chuyển tiếp Q03 | PARTIAL | NOT TESTED | PARTIAL | BLOCKED | PARTIAL | Business baseline; Q03 Recall@10 100%; cần xác minh pháp lý và chuyển tiếp |
| AT-06 | Tính chính xác của trích dẫn | PARTIAL | NOT TESTED | PARTIAL | BLOCKED | PARTIAL | Metadata 30/30 PASS; chưa xác minh từng nhận định với căn cứ pháp lý |
| AT-07 | Thiếu dữ kiện và thiếu căn cứ | PARTIAL | NOT TESTED | PARTIAL | BLOCKED | PARTIAL | Guardrail tests; cần kiểm tra hai tình huống SCRUM-51 và AI thật |
| AT-08 | Lưu và mở lại lịch sử | PARTIAL | NOT TESTED | PARTIAL | BLOCKED | PARTIAL | History persistence 30/30 PASS; chưa kiểm tra F5 và UI |
| AT-09 | Xuất Word và trạng thái v1.2 | PARTIAL | NOT TESTED | PARTIAL | BLOCKED | PARTIAL | Word export baseline, KT22; chưa xác minh Word từ câu trả lời AI thật và xuất chính thức |
| AT-10 | Nghiệm thu toàn luồng frontend | PARTIAL | BLOCKED | PARTIAL | BLOCKED | BLOCKED | Chưa có demo tích hợp chính thức; mới kiểm tra các thành phần backend |

Chi tiết đầu vào và tiêu chí kế thừa SCRUM-51-TEST-PLAN.md.

AT-05 giữ cả kiểm tra kỹ thuật và chuyển tiếp pháp lý.

AT-07 giữ hai tình huống clarify và abstain.

AT-09 áp dụng bổ sung KT22 của ma trận v1.2.

## 8. Bộ 30 câu hỏi AI đề xuất

### 8.1. Dataset

- Dataset ID: SCRUM-60-ACCEPTANCE-30.
- Tổng số câu: 30.
- Snapshot: v2.1-scrum58.
- SHA256: D100C788D2360059C30FF7A8E2CCFE31C387E796CE8CAFD352603BDAF8B12C6E.
- Dữ liệu local: 10 văn bản, 1676 chunks.
- Trạng thái rà soát chuyên môn: PENDING REVIEW.
- Người phối hợp đề xuất: Quân, Duyên.

### 8.2. Kết quả offline

| Hạng mục | Kết quả |
|---|---:|
| API technical PASS | 30/30 |
| API technical FAIL | 0 |
| API execution ERROR | 0 |
| History persistence PASS | 30/30 |
| Source metadata PASS | 30/30 |
| Clarify | 4 |
| Abstain | 26 |
| Answer | 0 |
| Real AI tested | 0/30 |

### 8.3. Retrieval

| Câu hỏi | Recall@10 |
|---|---:|
| Q01 | 100% |
| Q02 | 28.57% |
| Q03 | 100% |
| Q08 | 100% |
| Q16 | 100% |
| Q27 | 0% |
| Macro Recall@10 | 71.43% |

Phân bố kết quả:

- PASS: 4.
- PARTIAL: 1.
- MISS: 1.
- MANUAL_REVIEW: 22.
- NOT_APPLICABLE: 2.

Recall@10 chỉ tính trên 6 câu được script đánh giá bằng nhãn stable ID.

Không sử dụng kết quả này để xác nhận benchmark chính thức 250 câu hoặc chất lượng truy xuất của toàn bộ 30 câu.

### 8.4. Evidence

- acceptance_offline_20261219_185310.json
- acceptance_offline_20261219_185310.csv
- evaluation/metrics/scrum60_acceptance_runner.py
- evaluation/datasets/scrum60_acceptance_questions.json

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
| BL-60-01 | Chưa xác nhận URL và commit demo chung | Luân / Phúc | OPEN |
| BL-60-02 | Snapshot v2.1 đã nạp local; chưa xác nhận trên demo | Duyên / Luân | OPEN |
| BL-60-03 | Chưa có môi trường Real AI được phê duyệt | An / Luân / Phúc | OPEN |
| BL-60-04 | Chưa có SSO/MFA thực tế trên candidate | Luân / Phúc | OPEN |
| BL-60-05 | Thiếu văn bản sửa đổi và hướng dẫn liên quan | Duyên / Quân | OPEN |
| BL-60-06 | Chờ rà soát chuyên môn bộ 30 câu | Quân / Duyên | OPEN |
| BL-60-07 | Chưa xác nhận frontend tích hợp mới | Phước | OPEN |
| BL-60-08 | Candidate chưa tích hợp SCRUM-59 mới nhất | Thanh / Luân | OPEN |
| BL-60-09 | Chưa xác minh quyền xuất riêng, PDF và recipient/channel policy | Quân / Luân | OPEN |

Blocker không mặc định là lỗi phần mềm.

## 11. Defect tracking

| Defect ID | Test ID | Severity đề xuất | Người phối hợp đề xuất | Status | Retest |
|---|---|---|---|---|---|
| SCRUM60-RET-01 | Q02 | High | Thanh | OPEN | PENDING |
| SCRUM60-RET-02 | Q27 | High | Thanh | OPEN | PENDING |
| SCRUM60-DATA-01 | Q01, Q02, Q27, Q28 | High | Duyên | OPEN | PENDING |
| SCRUM60-DATA-02 | Q02, Q27 | High | Duyên / Luân | NEEDS_VERIFICATION | PENDING |
| SCRUM60-AI-01 | Q03, Q04, Q12 | Medium | An | NEEDS_VERIFICATION | BLOCKED_REAL_AI |
| SCRUM60-AI-02 | Q24–Q26 | Medium | An | NEEDS_VERIFICATION | BLOCKED_REAL_AI |

Chi tiết expected, actual, impact và điều kiện retest được lưu trong defect_report.md.

Các mã lỗi và người xử lý là đề xuất QA, chưa xác nhận đã tạo issue trên Jira.

## 12. Tổng hợp nghiệm thu cuối cùng

| Phạm vi | Total | PASS | FAIL | PARTIAL | BLOCKED | NOT TESTED |
|---|---:|---:|---:|---:|---:|---:|
| Phân quyền | 24 | 0 | 0 | 17 | 6 | 1 |
| Nghiệp vụ | 10 | 0 | 0 | 9 | 1 | 0 |
| Tổng | 34 | 0 | 0 | 26 | 7 | 1 |

Chưa có ca nào được xác nhận PASS toàn hệ thống vì chưa hoàn tất kiểm tra trên môi trường demo tích hợp và frontend.

Không sử dụng số lượng test tự động PASS thay cho số lượng ca nghiệm thu chính thức.

## 13. Điều kiện hoàn thành và bàn giao

- [x] Đối chiếu 24 ca phân quyền với Excel v1.2.
- [x] Chuẩn bị ma trận 10 ca nghiệm thu nghiệp vụ.
- [x] Thực hiện kiểm thử backend độc lập.
- [x] Thực hiện kiểm thử tích hợp AI offline.
- [x] Chuẩn bị 30 câu hỏi đề xuất.
- [x] Thực hiện kiểm thử kỹ thuật API trên 30 câu.
- [x] Ghi nhận vấn đề, severity và bằng chứng.
- [ ] Phối hợp với Quân (BA) rà soát và xác nhận bộ 30 câu hỏi kiểm thử nghiệp vụ.
- [ ] Kiểm thử trên demo tích hợp chính thức.
- [ ] Kiểm thử Real AI.
- [ ] Kiểm thử frontend và responsive.
- [ ] Kiểm thử SSO/MFA.
- [ ] Kiểm thử quyền xuất riêng và kênh xuất chính thức.
- [ ] Retest sau khi sửa lỗi.
- [ ] Xác nhận kết quả nghiệm thu với Quân.

## 14. Kết luận

SCRUM-60 đã hoàn thành phần kiểm thử kỹ thuật độc lập trong phạm vi backend và AI offline hiện có.

Kết quả gồm 68 test backend PASS, 99 test tích hợp AI offline PASS và 30/30 câu hỏi có API technical PASS, history persistence PASS.

Đã ghi nhận 3 vấn đề mở và 3 vấn đề cần xác minh thêm.

Chưa đủ điều kiện kết luận hệ thống đáp ứng toàn bộ RFP.

- Backend technical testing: COMPLETED WITHIN CURRENT SCOPE.
- Offline AI integration testing: COMPLETED.
- Real AI testing: BLOCKED.
- Frontend acceptance: PENDING.
- Defect retest: PENDING.
- Final system acceptance: NOT COMPLETED.