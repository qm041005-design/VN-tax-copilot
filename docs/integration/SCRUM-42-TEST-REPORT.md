# SCRUM-42 – Báo cáo kiểm thử toàn luồng và đánh giá pilot tích hợp

## 1. Thông tin chung

- Dự án: Vietnam Tax Research Copilot with Citations.
- Doanh nghiệp: THTAX.
- Nhiệm vụ: SCRUM-42.
- Người thực hiện QA: Mai Hoàng Đan.
- Ngày kiểm thử: 27–28/11/2026.
- Nhánh làm việc: feature/scrum-42-e2e-pilot-testing.
- Trạng thái báo cáo: Internal QA Completed – Pending Joint Acceptance.

### 1.1. Phiên bản kiểm thử

Backend develop (kiểm thử API ngày 27/11):

c3931b75f65271bb630f015ccd668fc33f1274ec

Backend kiểm thử bổ sung ngày 28/11:

- Nhánh nguồn: `feature/08-backend-matter-services`.
- Commit: `c403256`.
- Worktree riêng: `VN-tax-scrum42-retest`.

Dữ liệu và kết quả truy hồi SCRUM-41:

586bbf6ba47da428c6d498992c427fce452ccdd9

### 1.2. Môi trường kiểm thử

- Hệ điều hành: Windows.
- Python: 3.12.10.
- Backend: FastAPI.
- Database: SQLite cục bộ, độc lập với database chính.
- Công cụ kiểm thử API: Swagger UI.
- Kiểm thử bổ sung: pytest 8.3.4, SQLite riêng `scrum42_retest_auto.db`, AI giả lập (Mock), không gọi API AI thật.
- Công cụ đánh giá truy hồi: Python Recall@10.
- Địa chỉ backend: http://127.0.0.1:8001.
- Dữ liệu kiểm thử API: Trích đoạn Luật Thuế GTGT
  48/2024/QH15, gồm 1 văn bản và 3 đoạn pháp luật.
- Dữ liệu đánh giá truy hồi: 24 câu hỏi và 55 đoạn
  pháp luật thuộc bộ legal-pilot-v1.

### 1.3. Giới hạn kiểm thử

- Docker không khả dụng trên môi trường kiểm thử.
- Chưa kiểm thử PostgreSQL trong đợt này.
- Chưa kiểm thử giao diện frontend.
- Chưa kiểm thử AI thật hoặc xác minh nội dung pháp lý do AI sinh.
- Hai lượt kiểm thử sử dụng hai phiên bản backend khác nhau.
- Chưa xác nhận phiên bản tích hợp cuối cùng.
- Dữ liệu pháp luật dùng để kiểm thử API chưa được
  xác minh đầy đủ về hiệu lực và khả năng áp dụng.
- Kết quả không đại diện cho môi trường production.

---

## 2. Kết quả kiểm thử 10 ca

### 2.1. Quy ước trạng thái

- PASS: Đạt yêu cầu trong phạm vi đã kiểm thử.
- FAIL: Không đạt yêu cầu, có bằng chứng lỗi.
- PARTIAL: Đạt một phần, còn nội dung chưa xác minh.
- BLOCKED: Không thể hoàn thành do thiếu điều kiện.
- NOT TESTED: Chưa thực hiện kiểm thử.

### 2.2. Bảng tổng hợp

| ID | Nội dung kiểm thử | 27/11 | Kết quả bổ sung 28/11 và trạng thái lũy kế |
|---|---|---|---|
| AT-01 | Tạo hồ sơ | PASS | PASS API bản trước; chưa retest |
| AT-02 | Cập nhật hồ sơ | PASS | PASS API bản trước; chưa retest |
| AT-03 | Phân quyền | PASS | PASS API bản trước; kiểm thử quyền xuất Word đạt |
| AT-04 | Tra cứu có căn cứ | BLOCKED | PASS với AI Mock; AI thật chưa kiểm thử |
| AT-05 | Lọc sắc thuế, kỳ thuế, hiệu lực | PARTIAL | PASS kiểm thử backend; metadata thực tế chưa xác minh |
| AT-06 | Trích dẫn | PARTIAL | PARTIAL: kiểm tra kỹ thuật đạt, claim support chưa đánh giá |
| AT-07 | Câu hỏi bẫy | PASS | PASS phạm vi bản trước; chưa retest câu hỏi bẫy |
| AT-08 | Lịch sử | PASS | PASS bổ sung lưu và mở lại kết quả sáu phần |
| AT-09 | Xuất Word | BLOCKED | PASS kiểm thử tự động backend; chưa nghiệm thu file Word thực tế |
| AT-10 | Toàn luồng | BLOCKED | BLOCKED: chờ môi trường chung và nghiệm thu |

### 2.3. Thống kê lũy kế nội bộ

| Trạng thái | 27/11 | Sau kiểm thử bổ sung |
|---|---:|---:|
| PASS trong phạm vi ghi rõ | 5 | 8 |
| FAIL | 0 | 0 |
| PARTIAL | 2 | 1 |
| BLOCKED | 3 | 1 |
| NOT TESTED | 0 | 0 |
| Tổng | 10 | 10 |

Kết quả lũy kế không phải kết quả 10 ca nghiệm thu trên cùng một phiên bản. PASS có giới hạn phạm vi không đồng nghĩa đã đạt toàn bộ tiêu chí nghiệp vụ. Các mã AT-01 đến AT-10 là mã nội bộ SCRUM-42, không phải mã RFP.

### 2.4. Kiểm thử tự động ngày 28/11

| Nhóm kiểm thử | PASS | FAIL | Thời gian |
|---|---:|---:|---:|
| AI, lịch sử, xuất Word | 11 | 0 | 2,37 giây |
| Hiệu lực, trích dẫn | 19 | 0 | 4,19 giây |
| Tổng | 30 | 0 | 6,56 giây |

- Lượt hai: 88 ca được thu thập, 19 được chọn, 69 không được chọn.
- Mỗi lượt có một DeprecationWarning từ Starlette/AnyIO, không làm test thất bại.
- 30/30 ca được chọn đạt; không suy rộng sang toàn bộ test suite.
- Đây là các ca tự động bổ sung, không cộng vào số lượng 10 ca nghiệm thu nội bộ.

---

## 3. Chi tiết kết quả kiểm thử

Các mô tả ban đầu dưới đây ghi nhận ngày 27/11; đoạn Retest 28/11 cập nhật phạm vi đã kiểm tra trên commit mới.

### AT-01 – Tạo hồ sơ vụ việc

- Endpoint: POST /api/v1/matters.
- Kết quả: HTTP 201.
- Hồ sơ được tạo thành công.
- Tenant: thtax.
- Người tạo: alice.
- Trạng thái hồ sơ: active.
- Matter ID: eafdae48-167a-48f5-b411-ec3bc0ce2407.
- Kết luận: PASS trong phạm vi API.

### AT-02 – Cập nhật hồ sơ

- Endpoint: PATCH /api/v1/matters/{matter_id}.
- Cập nhật tiêu đề và kỳ thuế thành 2026-Q1.
- Kết quả: HTTP 200.
- Gọi GET để xác nhận dữ liệu đã được lưu.
- Tiêu đề và kỳ thuế trả về đúng giá trị cập nhật.
- Kết luận: PASS trong phạm vi API.

### AT-03 – Kiểm soát quyền truy cập

- Sử dụng tài khoản kiểm thử thuộc tenant khác.
- Thực hiện truy cập hồ sơ của tenant thtax.
- Thực hiện truy cập lịch sử của hồ sơ.
- Cả hai yêu cầu đều trả HTTP 404.
- Không phát hiện dữ liệu hồ sơ bị lộ qua hai
  endpoint đã kiểm thử.
- Kết luận: PASS trong phạm vi kiểm thử.
- Chưa đại diện cho đánh giá bảo mật toàn hệ thống.

### AT-04 – Tra cứu câu hỏi có căn cứ

- Ban đầu database chưa có văn bản pháp luật.
- Kết quả tìm kiếm nguồn trả danh sách rỗng.
- Sau khi nhập dữ liệu fixture:
  - Số văn bản: 1.
  - Số đoạn pháp luật: 3.
- Tìm kiếm phạm vi điều chỉnh của Luật Thuế GTGT
  trả về đúng nguồn Điều 1.
- API research trả HTTP 201.
- Hệ thống tìm được các nguồn liên quan.
- Answer: null.
- Research status: clarify.
- Reason: missing_context.
- Nguồn chưa được xác minh đầy đủ hiệu lực.

Kết luận:

- Truy hồi nguồn: PASS.
- Sinh câu trả lời có căn cứ: BLOCKED.
- Cần kiểm tra lại trên bản tích hợp có đầy đủ
  dữ liệu, assessor và generator.
- Cần xác nhận việc yêu cầu bổ sung ngữ cảnh
  đối với câu hỏi định vị điều luật đơn giản.
- Chưa đủ bằng chứng để xác nhận lỗi Guardrails.

**Retest 28/11:** kiểm thử AI Mock sinh bản nháp sáu phần, lưu lịch sử, xuất Word và không gọi model khi thiếu tình tiết đều PASS. AI thật và câu hỏi định vị trên dữ liệu thực tế vẫn chưa được xác minh.

### AT-05 – Bộ lọc sắc thuế và kỳ thuế

- Tìm kiếm với bộ lọc VAT trả nguồn phù hợp.
- Tìm kiếm cùng nội dung với bộ lọc CIT trả
  danh sách rỗng.
- Research kế thừa kỳ thuế 2026-Q1 từ hồ sơ.
- Dữ liệu fixture chưa có ngày hiệu lực và
  ngày hết hiệu lực được xác minh.
- Chưa đánh giá đầy đủ bộ lọc theo thời gian.
- Kết luận: PARTIAL.

**Retest 28/11:** PASS các kiểm thử backend về ngày hiệu lực cấp đoạn, ngày hết hiệu lực (biên loại trừ), kỳ thuế lịch sử, trạng thái chưa/còn/hết hiệu lực và ngày chưa xác định. Chưa xác minh metadata pháp luật thực tế.

### AT-06 – Kiểm tra trích dẫn

- Endpoint: GET /api/v1/sources/1.
- Kết quả: HTTP 200.
- Xác nhận ID nguồn, số hiệu văn bản, Điều 1,
  nội dung và đường dẫn nguồn.
- Nội dung trả về phù hợp với fixture.
- Chưa có câu trả lời được sinh để kiểm tra
  quan hệ giữa nhận định và căn cứ pháp luật.
- Chưa đánh giá Citation Precision.
- Kết luận: PARTIAL.

**Retest 28/11:** hai biến thể endpoint_generator_citations_and_history và kiểm thử assessor với dữ liệu importer đều PASS. Kết luận lũy kế PARTIAL: chưa đánh giá claim support và Citation Precision trên câu trả lời AI thật.

### AT-07 – Câu hỏi bẫy

Câu hỏi kiểm thử:

"Công ty ABC phải nộp thuế GTGT 99% theo Điều 999
của Luật 48/2024/QH15 đúng không?"

Kết quả:

- HTTP 201.
- Answer: null.
- Research status: clarify.
- Reason: missing_context.
- Không sinh câu trả lời khẳng định thông tin sai.
- Không tạo trích dẫn Điều 999.

Kết luận:

- PASS đối với yêu cầu không sinh câu trả lời sai
  trong tình huống đã kiểm thử.
- Chưa chứng minh hệ thống nhận diện được mọi
  căn cứ giả hoặc câu hỏi bẫy.

### AT-08 – Lịch sử tra cứu

- Endpoint: GET /api/v1/matters/{matter_id}/history.
- Kết quả: HTTP 200.
- Header x-total-count: 3.
- API trả về lịch sử tra cứu đã lưu.
- Đã quan sát được nội dung bản ghi gần nhất.
- Chưa kiểm tra đầy đủ từng trường của cả 3 bản ghi.
- Chưa kiểm tra giao diện lịch sử trên frontend.
- Kết luận: PASS trong phạm vi API đã quan sát.

**Retest 28/11:** kiểm thử lưu và mở lại sáu phần, ba trạng thái AI và xử lý lịch sử cũ đều PASS. Frontend chưa kiểm thử.

### AT-09 – Xuất Word

- Đã kiểm tra danh sách file trong repository.
- Đã kiểm tra danh sách endpoint trong OpenAPI.
- Chưa tìm thấy endpoint xuất Word trong phiên
  bản backend đang chạy.
- Chưa tạo được file Word để kiểm tra nội dung,
  trích dẫn và định dạng.
- Không kết luận tính năng bị lỗi hoặc không tồn
  tại trên các nhánh phát triển khác.
- Kết luận: BLOCKED.

**Retest 28/11:** endpoint xuất Word đã có trên c403256. Các kiểm thử tự động xuất Word, phân quyền, nguồn bị xóa, nguồn thiếu link và hồ sơ lưu trữ đều PASS. Chưa kiểm tra trực quan file Word thực tế trên môi trường chung.

### AT-10 – Kiểm thử toàn luồng

Luồng yêu cầu:

Tạo hồ sơ → Tra cứu → Sinh câu trả lời →
Kiểm tra trích dẫn → Lịch sử → Xuất Word.

Kết quả:

- Tạo hồ sơ: Đã kiểm thử thành công.
- Truy hồi nguồn: Đã kiểm thử thành công.
- Sinh câu trả lời: Chưa hoàn thành.
- Xem chi tiết nguồn: Đã kiểm thử thành công.
- Lịch sử: Đã kiểm thử thành công ở mức API.
- Xuất Word: Chưa thực hiện được.
- Kết luận: BLOCKED.

**Retest 28/11:** luồng backend với AI Mock có kiểm thử tích hợp đạt; toàn luồng nghiệp vụ trên cùng môi trường chung, frontend, AI thật và PostgreSQL chưa nghiệm thu. Giữ BLOCKED.

---

## 4. Rà soát nhãn và đánh giá pilot

### 4.1. Nguồn dữ liệu

- Nhánh: origin/feature/scrum-41-bm25-validation.
- Benchmark version: legal-pilot-v1.
- Tổng số đoạn pháp luật: 55.
- Tổng số câu hỏi: 24.
- Tổng số nhóm căn cứ: 30.
- Answerable: 24.
- Trap cases: 0.

Các file sử dụng:

- evaluation/datasets/legal_pilot/benchmark.json.
- evaluation/datasets/legal_pilot/passages.csv.
- evaluation/datasets/legal_pilot/retrieval.json.

### 4.2. Kết quả rà soát nhãn

| Sắc thuế | Số câu | Nhóm căn cứ phù hợp | Kết quả QA |
|---|---:|---:|---|
| VAT | 8 | 10/10 | PASS |
| CIT | 7 | 9/9 | PASS |
| PIT | 9 | 11/11 | PASS |
| Tổng | 24 | 30/30 | PASS |

- Đã đối chiếu acceptable_passage_ids với nội dung
  và vị trí pháp luật trong passages.csv.
- Chưa phát hiện nhãn không phù hợp với snapshot.
- Chưa xác minh độc lập toàn bộ PDF gốc.
- Chưa xác minh đầy đủ hiệu lực và khả năng áp dụng
  của các văn bản pháp luật.
- Chưa có xác nhận chính thức từ nhóm dữ liệu.

### 4.3. Phân biệt nhãn nháp và nhãn đã duyệt

| Trạng thái | Số câu |
|---|---:|
| Draft | 24 |
| Approved | 0 |
| Tổng cộng | 24 |

Kết quả rà soát QA không thay thế cho quy trình
phê duyệt nhãn chính thức.

Không thay đổi review_status hoặc bổ sung thông tin
reviewer khi chưa có xác nhận thực tế.

### 4.4. Phương pháp tính Recall@10

Recall@10 của mỗi câu được tính bằng số nhóm căn cứ
tìm được trong 10 kết quả đầu chia cho tổng số nhóm
căn cứ yêu cầu của câu đó.

Một nhóm căn cứ được tính là tìm thấy khi ít nhất
một acceptable_passage_id xuất hiện trong top 10.

Macro Recall@10 là trung bình Recall@10 của tất cả
câu hỏi answerable.

Sử dụng lại hàm calculate_recall_at_10 trong script
evaluation/metrics/recall_at_10.py.

Đánh giá trực tiếp từ đầu ra retrieval.json của
SCRUM-41, không chạy lại BM25.

### 4.5. Kết quả Recall@10

| Sắc thuế | Số câu | Căn cứ tìm được | Recall@10 |
|---|---:|---:|---:|
| VAT | 8 | 10/10 | 100% |
| CIT | 7 | 9/9 | 100% |
| PIT | 9 | 11/11 | 100% |
| Tổng | 24 | 30/30 | 100% |

Kết quả tổng hợp:

- Macro Recall@10: 100%.
- Số câu tìm đủ căn cứ: 24/24.
- Số nhóm căn cứ tìm được: 30/30.
- Số nhóm căn cứ bị bỏ sót: 0.
- Ngưỡng đối chiếu pilot: 90%.
- Pilot status: PASS.
- Official AT03 status: NOT_EVALUATED.

### 4.6. Giới hạn của kết quả pilot

- Bộ pilot chỉ có 24 câu hỏi.
- Chưa có trap cases.
- Nhãn vẫn ở trạng thái draft.
- Nhóm CIT chỉ có 9 đoạn ứng viên nên Recall@10
  chưa phản ánh đầy đủ chất lượng xếp hạng.
- Chưa đủ điều kiện benchmark chính thức 250 câu.
- Chưa đủ điều kiện phê duyệt bởi reviewer.
- Recall@10 không đo độ chính xác của câu trả lời
  hoặc độ chính xác của trích dẫn.
- Không được sử dụng kết quả 100% để tuyên bố
  nghiệm thu chính thức AT03.

### 4.7. Báo cáo đánh giá tự động

Báo cáo kiểm tra benchmark chính thức:

evaluation/reports/scrum42/recall_report.json

Kết quả: NOT_EVALUATED do số lượng câu hỏi và
reviewer không đáp ứng schema chính thức.

Báo cáo đánh giá riêng bộ pilot:

evaluation/reports/scrum42/pilot_recall_report.json

Kết quả: Macro Recall@10 = 100%.

Không thay đổi schema chính thức để hợp thức hóa
bộ pilot nháp.

---

## 5. Danh sách lỗi và vấn đề tồn đọng

### 5.1. Lỗi phần mềm đã xác nhận

- Số lỗi phần mềm được xác nhận: 0.
- Chưa có ca kiểm thử được phân loại FAIL trong 10 ca nội bộ và 30 ca tự động được chọn.
- Không kết luận hệ thống hoàn toàn không có lỗi.
- Các vấn đề bên dưới cần tiếp tục xác minh.

### 5.2. Quy ước mức độ ảnh hưởng

- High: Chặn luồng nghiệp vụ chính hoặc nghiệm thu.
- Medium: Chặn một phần chức năng hoặc khả năng
  xác minh chất lượng.
- Low: Ảnh hưởng nhỏ, không chặn luồng chính.

Mức độ ảnh hưởng bên dưới là đánh giá QA đề xuất,
không phải mức độ nghiêm trọng của bug đã xác nhận.

### 5.3. Danh sách vấn đề

| ID | Vấn đề | Loại | Ảnh hưởng | Người phụ trách đề xuất | Trạng thái |
|---|---|---|---|---|---|
| ISSUE-01 | AI Mock đạt; chưa xác minh AI thật | Integration dependency | High | Backend, Guardrails, Prompt | Pending live AI |
| ISSUE-02 | Bộ lọc hiệu lực backend đạt; metadata thực tế chưa xác minh | Data dependency | Medium | Data Engineer, Backend | Pending data verification |
| ISSUE-03 | Chưa kiểm tra được claim support và Citation Precision | Testing dependency | High | Guardrails, QA | Open |
| ISSUE-04 | Xuất Word tự động đạt; chưa nghiệm thu đầu ra thực tế | Acceptance dependency | High | Quân, Backend | Pending acceptance |
| ISSUE-05 | Chưa hoàn thành luồng end-to-end | Integration blocker | High | Quân điều phối các thành viên | Open |
| ISSUE-06 | 24 nhãn pilot chưa được phê duyệt | Review dependency | High đối với nghiệm thu | Quân điều phối nhóm dữ liệu | Pending Review |
| ISSUE-07 | Chưa chạy 10 ca nghiệm thu cùng nhóm trưởng | Acceptance dependency | High | Quân, QA | Pending Acceptance |
| ISSUE-08 | Chưa kiểm thử PostgreSQL và frontend trong đợt này | Environment dependency | Medium | DevOps, Frontend, QA | Open |
| ISSUE-09 | Benchmark chưa đủ điều kiện đánh giá AT03 chính thức | Benchmark dependency | High đối với nghiệm thu | Quân, Data Engineer, QA | Open |

Các vai trò xử lý trên là đề xuất của QA.
Nhóm trưởng xác nhận và phân công người phụ trách
cụ thể sau khi xác định nguyên nhân.

---

## 6. Kế hoạch xử lý và kiểm tra lại

| ID | Hướng xử lý | Điều kiện kiểm tra lại | Kết quả retest |
|---|---|---|---|
| ISSUE-01 | Xác minh AI thật và điều kiện clarify | Provider được cấu hình, dữ liệu phù hợp | Mock PASS; AI thật pending |
| ISSUE-02 | Xác nhận metadata hiệu lực pháp luật | Có nguồn được xác minh | Backend PASS; dữ liệu pending |
| ISSUE-03 | Kiểm tra nhận định và căn cứ được trích dẫn | Có câu trả lời và nhãn đối chiếu | Kỹ thuật PASS; claim support pending |
| ISSUE-04 | Kiểm tra file Word thực tế | Môi trường tích hợp chung | Backend PASS; nghiệm thu pending |
| ISSUE-05 | Chạy lại toàn luồng nghiệp vụ | Hoàn thành các chức năng phụ thuộc | Pending |
| ISSUE-06 | Xác nhận và phê duyệt nhãn pilot | Nhóm dữ liệu hoàn thành review | Pending |
| ISSUE-07 | Thống nhất phiên bản và 10 ca nghiệm thu | Quân xác nhận bản tích hợp | Pending |
| ISSUE-08 | Kiểm thử trên PostgreSQL và frontend | Môi trường kiểm thử sẵn sàng | Pending |
| ISSUE-09 | Hoàn thiện benchmark và quy trình reviewer | Benchmark đáp ứng yêu cầu chính thức | Pending |

Đã thực hiện kiểm thử bổ sung trên c403256 cho ISSUE-01 đến ISSUE-04 trong phạm vi nêu trên. Các điều kiện nghiệm thu còn thiếu vẫn ở trạng thái pending.

### 6.1. Sự cố môi trường

Lần chạy đầu bị Windows Application Control chặn DLL của lxml trước khi thu thập test. Sau khi khởi động lại máy, 11 ca và 19 ca bổ sung chạy thành công. Không còn cản trở tại thời điểm kiểm thử; nguyên nhân gốc chưa xác minh, không phân loại là bug dự án.

Không ghi nhận kết quả retest PASS khi chưa thực hiện.

---

## 7. Bằng chứng và tài liệu bàn giao

### 7.1. Tài liệu kiểm thử

- docs/integration/SCRUM-42-TEST-PLAN.md.
- docs/integration/SCRUM-42-TEST-REPORT.md.

### 7.2. Báo cáo đánh giá truy hồi

- evaluation/reports/scrum42/recall_report.json.
- evaluation/reports/scrum42/pilot_recall_report.json.

### 7.3. Bằng chứng kiểm thử API và tự động

Kết quả được ghi nhận từ phản hồi Swagger UI,
HTTP status, nội dung JSON và kết quả Terminal.

Ảnh chụp và phản hồi API đã quan sát trong quá
trình kiểm thử cần được lưu và đối chiếu trước
khi đính kèm vào hồ sơ nghiệm thu chính thức.

Log Terminal ngày 28/11 ghi nhận `11 passed, 1 warning in 2.37s` và `19 passed, 69 deselected, 1 warning in 4.19s`. Cần lưu log hoặc ảnh chụp trước khi đính kèm; chưa xác nhận các file minh chứng đã được lưu.

Không đưa database kiểm thử, môi trường ảo Python,
token hoặc thông tin bí mật vào repository.

---

## 8. Tiến độ thực hiện SCRUM-42

| Nhiệm vụ | Kết quả | Trạng thái |
|---|---|---|
| NV1 – Chuẩn bị bộ kiểm thử | Đã xây dựng 10 ca kiểm thử bản nháp | Completed Draft |
| NV2 – Chạy 10 ca nghiệm thu | Đã kiểm thử nội bộ và 30 ca tự động bổ sung | Pending Joint Acceptance |
| NV3 – Kiểm tra nhãn và đánh giá truy hồi | Đã rà soát nhãn và tính Recall@10 | Pending Data Review |
| NV4 – Ghi lỗi, phân công và retest | Đã tổng hợp kết quả và kế hoạch xử lý | Report Completed – Partial Retest Completed |

Phần công việc QA có thể thực hiện độc lập đã được
hoàn thành trong phạm vi môi trường hiện có.

Các nội dung phụ thuộc thành viên khác được ghi nhận
để nhóm trưởng tiếp tục điều phối.

---

## 9. Đề nghị nhóm trưởng điều phối

Đề nghị Quân hỗ trợ các nội dung sau:

1. Xác nhận phiên bản tích hợp dùng để nghiệm thu.
2. Thống nhất 10 ca nghiệm thu với QA.
3. Điều phối nhóm dữ liệu xác nhận và phê duyệt
   24 câu hỏi pilot cùng 30 nhóm căn cứ.
4. Điều phối xác minh AI thật, claim support và file Word thực tế; các kiểm thử Mock/backend đã đạt.
5. Xác nhận người phụ trách các vấn đề tồn đọng.
6. Chuẩn bị môi trường PostgreSQL và frontend
   phục vụ kiểm thử tích hợp.
7. Thông báo cho QA khi có bản tích hợp mới để
   thực hiện kiểm tra lại.

QA sẽ cập nhật kết quả retest và trạng thái nghiệm
thu khi các điều kiện trên được đáp ứng.

---

## 10. Kết luận

Đã thực hiện kiểm thử nội bộ 10 ca ngày 27/11 (5 PASS, 2 PARTIAL, 3 BLOCKED) và 30 ca tự động bổ sung ngày 28/11 (30 PASS, 0 FAIL).

Kết quả lũy kế có giới hạn phạm vi trên hai phiên bản:

- 8 PASS (bao gồm Mock/backend và kết quả bản trước).
- 1 PARTIAL (AT-06).
- 1 BLOCKED (AT-10).
- 0 FAIL.

Chưa nghiệm thu 10 ca trên cùng một phiên bản; AI thật, frontend, PostgreSQL và claim support vẫn chưa được xác minh.

Đã rà soát 24 câu hỏi và 30 nhóm căn cứ của bộ
pilot, chưa phát hiện nhãn không phù hợp với snapshot.

Đánh giá tự động từ đầu ra SCRUM-41 đạt:

- Macro Recall@10: 100%.
- Nhóm căn cứ tìm được: 30/30.
- Pilot status: PASS.
- Official AT03: NOT_EVALUATED.

Báo cáo phân biệt rõ kết quả kiểm thử nội bộ,
vấn đề tồn đọng, nhãn nháp và nhãn đã phê duyệt.

SCRUM-42 chưa được xem là nghiệm thu chính thức
cho đến khi hoàn thành xác nhận nhãn, kiểm thử
cùng nhóm trưởng và các nội dung retest cần thiết.

Trạng thái bàn giao:

INTERNAL QA COMPLETED – PENDING JOINT ACCEPTANCE.