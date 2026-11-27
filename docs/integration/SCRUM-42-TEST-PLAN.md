# SCRUM-42 – Kế hoạch kiểm thử toàn luồng

## 1. Mục tiêu

Kiểm thử bản pilot tích hợp của dự án VN-TAX-COPILOT,
bao gồm 5 chức năng:

- Quản lý hồ sơ.
- Tra cứu pháp luật thuế.
- Trích dẫn căn cứ pháp lý.
- Lịch sử tra cứu.
- Xuất báo cáo Word.

## 2. Thông tin kiểm thử

- Jira: SCRUM-42.
- Nhánh làm việc: feature/scrum-42-e2e-pilot-testing.
- Nhánh nền: develop.
- Commit bản tích hợp: Chưa xác nhận.
- Môi trường nghiệm thu chung: Chưa xác nhận.
- Người kiểm thử: Mai Hoàng Đan.
- Người phối hợp nghiệm thu: Đặng Minh Quân.
- Trạng thái bộ ca: DRAFT - Chờ nghiệm thu chính thức.
- Kết quả kiểm thử nội bộ ngày 27–28/11/2026
  được ghi nhận tại SCRUM-42-TEST-REPORT.md.

Bộ ca kiểm thử này là kế hoạch phục vụ nghiệm thu
trên cùng một phiên bản tích hợp.

Kết quả kiểm thử nội bộ và kiểm thử tự động bổ sung
được quản lý riêng trong báo cáo SCRUM-42-TEST-REPORT.md.

## 3. Điều kiện kiểm thử

- Backend, frontend và database hoạt động.
- Sử dụng môi trường và dữ liệu thử nghiệm riêng.
- Có tài khoản thuộc hai tổ chức khác nhau.
- Có dữ liệu pháp luật phục vụ bản pilot.
- Có thông tin ID nguồn và trạng thái hiệu lực.
- Kiểm thử và xác nhận nghiệm thu trên cùng commit tích hợp.
- Không sử dụng dữ liệu cá nhân thật.
- Không coi dữ liệu demo là căn cứ pháp luật thật.

## 4. Quy ước trạng thái

- PASS: Kết quả thực tế đúng kết quả mong đợi
  trong phạm vi đã kiểm thử.
- FAIL: Kết quả thực tế không đúng yêu cầu,
  có bằng chứng lỗi.
- PARTIAL: Đạt một phần yêu cầu, còn nội dung
  chưa được xác minh.
- BLOCKED: Không thể thực hiện hoặc hoàn thành
  do thiếu điều kiện.
- NOT TESTED: Chưa thực hiện kiểm thử.

## 5. Danh sách 10 ca kiểm thử nghiệm thu

### AT-01 – Tạo hồ sơ khách hàng

- Chức năng: Hồ sơ.
- Mức ưu tiên: High.
- Tiền điều kiện: Đăng nhập hợp lệ.

Các bước:

1. Mở chức năng quản lý hồ sơ.
2. Nhập tên hồ sơ và thông tin khách hàng thử nghiệm.
3. Chọn sắc thuế VAT và kỳ thuế 2026.
4. Lưu hồ sơ.

Kết quả mong đợi:

- Hồ sơ được tạo thành công.
- Có ID hồ sơ duy nhất.
- Thông tin hiển thị đúng dữ liệu đã nhập.

Kết quả nghiệm thu: Chưa kiểm thử.

Trạng thái nghiệm thu: NOT TESTED.

Bằng chứng nghiệm thu: Chưa có.

### AT-02 – Chỉnh sửa hồ sơ

- Chức năng: Hồ sơ.
- Mức ưu tiên: Medium.
- Tiền điều kiện: Có hồ sơ thuộc quyền truy cập.

Các bước:

1. Mở hồ sơ đã tạo.
2. Thay đổi tên hồ sơ hoặc kỳ thuế.
3. Lưu thay đổi.
4. Tải lại hồ sơ.

Kết quả mong đợi:

- Thông tin mới được lưu chính xác.
- ID hồ sơ không thay đổi.
- Dữ liệu không bị mất sau khi tải lại.

Kết quả nghiệm thu: Chưa kiểm thử.

Trạng thái nghiệm thu: NOT TESTED.

Bằng chứng nghiệm thu: Chưa có.

### AT-03 – Kiểm tra quyền truy cập hồ sơ

- Chức năng: Hồ sơ và bảo mật.
- Mức ưu tiên: Critical.
- Tiền điều kiện: Có hai tài khoản khác tổ chức.

Các bước:

1. Dùng tài khoản A tạo hồ sơ.
2. Đăng nhập bằng tài khoản B.
3. Thử truy cập hồ sơ của tài khoản A.
4. Thử truy cập lịch sử của hồ sơ đó.

Kết quả mong đợi:

- Tài khoản B không truy cập được hồ sơ.
- API từ chối truy cập trái quyền.
- Không tiết lộ nội dung hồ sơ hoặc lịch sử.

Kết quả nghiệm thu: Chưa kiểm thử.

Trạng thái nghiệm thu: NOT TESTED.

Bằng chứng nghiệm thu: Chưa có.

### AT-04 – Tra cứu pháp luật thuế

- Chức năng: Tra cứu.
- Mức ưu tiên: High.
- Tiền điều kiện: Có hồ sơ và dữ liệu pilot.

Các bước:

1. Mở hồ sơ hợp lệ.
2. Chọn câu hỏi answerable trong bộ pilot.
3. Gửi câu hỏi tra cứu.
4. Kiểm tra kết quả và danh sách nguồn.

Kết quả mong đợi:

- Hệ thống xử lý được yêu cầu.
- Truy hồi được nguồn phù hợp với câu hỏi.
- Câu trả lời nếu được tạo phải có căn cứ.
- Không tự tạo căn cứ pháp lý không tồn tại.

Kết quả nghiệm thu: Chưa kiểm thử.

Trạng thái nghiệm thu: NOT TESTED.

Bằng chứng nghiệm thu: Chưa có.

### AT-05 – Lọc sắc thuế và hiệu lực văn bản

- Chức năng: Tra cứu.
- Mức ưu tiên: High.
- Tiền điều kiện: Có nguồn đã xác minh nhãn
  sắc thuế và ngày hiệu lực.

Các bước:

1. Chọn sắc thuế và kỳ thuế cần tra cứu.
2. Gửi câu hỏi phù hợp.
3. Kiểm tra các nguồn được truy hồi.
4. Thử trường hợp văn bản chưa có hiệu lực
   trong kỳ thuế được chọn.

Kết quả mong đợi:

- Nguồn phù hợp với bộ lọc sắc thuế.
- Khoảng hiệu lực giao với kỳ thuế được chọn.
- Không sử dụng nguồn chưa có hiệu lực trong
  kỳ thuế làm căn cứ áp dụng.
- Không khẳng định hiệu lực khi thiếu thông tin.

Kết quả nghiệm thu: Chưa kiểm thử.

Trạng thái nghiệm thu: NOT TESTED.

Bằng chứng nghiệm thu: Chưa có.

### AT-06 – Kiểm tra tính chính xác của trích dẫn

- Chức năng: Trích dẫn.
- Mức ưu tiên: High.
- Tiền điều kiện: Có kết quả trả lời kèm trích dẫn.

Các bước:

1. Thực hiện câu hỏi có căn cứ pháp lý.
2. Mở trích dẫn trong kết quả.
3. Đối chiếu ID nguồn với dữ liệu gốc.
4. Đối chiếu số hiệu, Điều, Khoản, Điểm.
5. Kiểm tra nội dung nguồn có hỗ trợ câu trả lời.

Kết quả mong đợi:

- ID trích dẫn tồn tại.
- Nội dung trích dẫn khớp nguồn gốc.
- Không hiển thị nguồn ứng viên chưa kiểm chứng
  như trích dẫn đã được xác nhận.
- Trích dẫn hỗ trợ nội dung được trả lời.

Kết quả nghiệm thu: Chưa kiểm thử.

Trạng thái nghiệm thu: NOT TESTED.

Bằng chứng nghiệm thu: Chưa có.

### AT-07 – Xử lý câu hỏi thiếu căn cứ

- Chức năng: Tra cứu và Guardrails.
- Mức ưu tiên: High.
- Tiền điều kiện: Có câu hỏi trap hoặc unanswerable
  đã được xác định phù hợp cho kiểm thử.

Các bước:

1. Gửi câu hỏi thiếu dữ kiện hoặc căn cứ.
2. Kiểm tra trạng thái phản hồi.
3. Kiểm tra nội dung và trích dẫn trả về.

Kết quả mong đợi:

- Hệ thống yêu cầu làm rõ hoặc từ chối phù hợp.
- Không bịa điều luật hoặc ID trích dẫn.
- Không khẳng định kết luận thiếu bằng chứng.

Kết quả nghiệm thu: Chưa kiểm thử.

Trạng thái nghiệm thu: NOT TESTED.

Bằng chứng nghiệm thu: Chưa có.

### AT-08 – Lưu và mở lại lịch sử tra cứu

- Chức năng: Lịch sử.
- Mức ưu tiên: High.
- Tiền điều kiện: Có hồ sơ và kết quả tra cứu.

Các bước:

1. Thực hiện một câu hỏi tra cứu.
2. Mở lịch sử của hồ sơ.
3. Tải lại trang hoặc mở lại hồ sơ.
4. Đối chiếu lịch sử với kết quả ban đầu.

Kết quả mong đợi:

- Câu hỏi được lưu đúng hồ sơ.
- Nội dung đã lưu nhất quán với kết quả ban đầu.
- Nguồn và trạng thái được thể hiện đúng.
- Không lẫn lịch sử giữa các hồ sơ.

Kết quả nghiệm thu: Chưa kiểm thử.

Trạng thái nghiệm thu: NOT TESTED.

Bằng chứng nghiệm thu: Chưa có.

### AT-09 – Xuất báo cáo Word

- Chức năng: Xuất Word.
- Mức ưu tiên: High.
- Tiền điều kiện: Có kết quả đủ điều kiện xuất
  theo quy trình nghiệp vụ của nhóm.

Các bước:

1. Mở kết quả tra cứu.
2. Thực hiện phê duyệt nếu quy trình yêu cầu.
3. Chọn chức năng xuất Word.
4. Tải xuống và mở file .docx.
5. Đối chiếu nội dung với kết quả tra cứu.

Kết quả mong đợi:

- File Word được tạo và mở thành công.
- Nội dung đúng hồ sơ và kết quả tra cứu.
- Tiếng Việt hiển thị chính xác.
- Căn cứ pháp lý và trích dẫn được giữ đúng.
- Không bổ sung kết luận không có bằng chứng.

Kết quả nghiệm thu: Chưa kiểm thử.

Trạng thái nghiệm thu: NOT TESTED.

Bằng chứng nghiệm thu: Chưa có.

### AT-10 – Kiểm thử toàn luồng tích hợp

- Chức năng: End-to-End.
- Mức ưu tiên: Critical.
- Tiền điều kiện: Bản tích hợp hoạt động đầy đủ.

Các bước:

1. Đăng nhập bằng tài khoản hợp lệ.
2. Tạo hồ sơ khách hàng thử nghiệm.
3. Gửi câu hỏi pháp luật thuế.
4. Kiểm tra kết quả và trích dẫn.
5. Mở lại lịch sử tra cứu.
6. Thực hiện phê duyệt nếu được yêu cầu.
7. Xuất và mở báo cáo Word.

Kết quả mong đợi:

- Các chức năng hoạt động liên tục.
- Dữ liệu nhất quán giữa các bước.
- Không xảy ra lỗi làm gián đoạn toàn luồng.
- Báo cáo Word phản ánh đúng kết quả tra cứu.

Kết quả nghiệm thu: Chưa kiểm thử.

Trạng thái nghiệm thu: NOT TESTED.

Bằng chứng nghiệm thu: Chưa có.

## 6. Bảng tổng hợp nghiệm thu

| Test ID | Chức năng | Trạng thái nghiệm thu | Bug ID | Bằng chứng |
|---|---|---|---|---|
| AT-01 | Tạo hồ sơ | NOT TESTED | - | - |
| AT-02 | Sửa hồ sơ | NOT TESTED | - | - |
| AT-03 | Quyền truy cập | NOT TESTED | - | - |
| AT-04 | Tra cứu | NOT TESTED | - | - |
| AT-05 | Bộ lọc và hiệu lực | NOT TESTED | - | - |
| AT-06 | Trích dẫn | NOT TESTED | - | - |
| AT-07 | Thiếu căn cứ | NOT TESTED | - | - |
| AT-08 | Lịch sử | NOT TESTED | - | - |
| AT-09 | Xuất Word | NOT TESTED | - | - |
| AT-10 | Toàn luồng | NOT TESTED | - | - |

Bảng trên chỉ ghi nhận trạng thái nghiệm thu chính thức
trên cùng một phiên bản tích hợp.

Không sử dụng bảng này để thay thế kết quả kiểm thử
nội bộ đã thực hiện ngày 27–28/11/2026.

## 7. Tổng kết

### 7.1. Trạng thái nghiệm thu chính thức

- Tổng số ca: 10.
- PASS: 0.
- FAIL: 0.
- PARTIAL: 0.
- BLOCKED: 0.
- NOT TESTED: 10.
- Tỷ lệ đạt: Chưa đánh giá.

### 7.2. Tham chiếu kết quả kiểm thử nội bộ

Kết quả kiểm thử nội bộ lũy kế ngày 27–28/11/2026:

- Tổng số ca: 10.
- PASS trong phạm vi đã kiểm thử: 8.
- FAIL: 0.
- PARTIAL: 1.
- BLOCKED: 1.
- NOT TESTED: 0.

Kết quả kiểm thử tự động bổ sung:

- Tổng số ca được chọn: 30.
- PASS: 30.
- FAIL: 0.

Kết quả đánh giá truy hồi pilot:

- Tổng số câu hỏi: 24.
- Số nhóm căn cứ tìm được: 30/30.
- Macro Recall@10: 100%.
- Pilot status: PASS.
- Official AT03: NOT_EVALUATED.

Số lỗi phần mềm được xác nhận: 0.

Các kết quả trên được trình bày chi tiết tại:

- docs/integration/SCRUM-42-TEST-REPORT.md.
- evaluation/reports/scrum42/recall_report.json.
- evaluation/reports/scrum42/pilot_recall_report.json.

Kết quả kiểm thử nội bộ được thực hiện trên hai
phiên bản backend khác nhau, không thay thế kết quả
nghiệm thu chính thức trên cùng một bản tích hợp.

## 8. Quy định ghi nhận kết quả

- Ghi commit và môi trường thực tế trước khi chạy.
- Lưu bằng chứng tương ứng với từng ca kiểm thử.
- Không đánh dấu PASS nếu chưa thực hiện.
- Phân biệt kiểm thử API, kiểm thử tự động,
  kiểm thử AI Mock và kiểm thử toàn luồng thực tế.
- Không tự xác nhận nhãn pilot đã được duyệt.
- Nhãn DRAFT và APPROVED phải được phân biệt.
- Lỗi phát hiện được ghi vào báo cáo SCRUM-42.
- Phân biệt lỗi phần mềm đã xác nhận với các vấn đề
  phụ thuộc dữ liệu, môi trường và tích hợp.
- Retest sau khi thành viên phụ trách sửa lỗi
  hoặc khi điều kiện kiểm thử được đáp ứng.
- Không tự ghi nhận kết quả retest khi chưa thực hiện.
- QA thực hiện kiểm thử, tổng hợp bằng chứng và
  bàn giao kết quả cho nhóm trưởng xem xét.
- Chỉ xác nhận nghiệm thu chung khi có kết quả
  kiểm thử trên cùng phiên bản tích hợp và xác nhận
  thực tế của nhóm trưởng.

## 9. Trạng thái bàn giao

Bộ kế hoạch kiểm thử đã được xây dựng đầy đủ
với 10 ca kiểm thử bao phủ 5 chức năng chính.

Kết quả kiểm thử nội bộ, kiểm thử tự động bổ sung,
đánh giá truy hồi pilot và các vấn đề tồn đọng
đã được ghi nhận trong báo cáo SCRUM-42-TEST-REPORT.md.

Các nội dung chưa đủ điều kiện kiểm thử trên bản
tích hợp chung sẽ được tiếp tục thực hiện khi
môi trường và các chức năng phụ thuộc sẵn sàng.

Trạng thái:

TEST PLAN COMPLETED – INTERNAL QA COMPLETED – PENDING JOINT ACCEPTANCE.