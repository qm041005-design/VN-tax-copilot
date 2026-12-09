# SCRUM-51 – Kế hoạch nghiệm thu 10 ca trên cùng bản demo

## 1. Mục tiêu

- Sử dụng lại bộ 10 ca kiểm thử AT-01 đến AT-10 của SCRUM-42.
- Bổ sung các bước thao tác trực tiếp trên frontend.
- Thực hiện nghiệm thu trên cùng commit tích hợp và snapshot dữ liệu pháp luật.
- Kiểm tra quản lý hồ sơ, phân quyền, hỏi đáp, hỏi bổ sung, trích dẫn, lịch sử và xuất Word.
- Phân biệt kết quả AI giả lập (Mock AI) và AI thực tế (Real AI).
- Ghi nhận lỗi, phân công xử lý và kiểm tra lại sau khi sửa.

## 2. Thông tin kiểm thử

- Dự án: VN-TAX-COPILOT.
- Sprint: Sprint 4.
- Jira: SCRUM-51.
- Người thực hiện: Mai Hoàng Đan.
- Nhánh làm việc: feature/scrum-51-demo-acceptance.
- Commit nền soạn tài liệu: 5fc3cab.
- Commit bản demo nghiệm thu: Chưa xác nhận.
- Phiên bản snapshot: Chưa xác nhận.
- SHA-256 snapshot: Chưa xác nhận.
- Địa chỉ frontend: Chưa xác nhận.
- Địa chỉ backend: Chưa xác nhận.
- Môi trường database: Chưa xác nhận.
- Cấu hình Mock AI: Chưa xác nhận.
- Provider và model Real AI: Chưa xác nhận.
- Ngày thực hiện kiểm thử: Chưa thực hiện.

Commit nền soạn tài liệu không mặc định là commit bản demo nghiệm thu.

## 3. Điều kiện kiểm thử

- Frontend, backend và database hoạt động.
- Các thành phần thuộc cùng bản tích hợp đã xác định.
- Snapshot dữ liệu được xác định phiên bản và mã kiểm tra SHA-256.
- Có hai tài khoản thử nghiệm thuộc hai tenant khác nhau.
- Có dữ liệu pháp luật phù hợp với câu hỏi kiểm thử.
- Có cấu hình Mock AI và Real AI hợp lệ.
- Có trình duyệt và phần mềm đọc file DOCX.
- Chỉ sử dụng thông tin khách hàng giả lập.
- Không ghi API key, token hoặc thông tin bí mật vào báo cáo.

Mock AI và Real AI phải được kiểm thử trên cùng commit và cùng snapshot dữ liệu pháp luật. Việc thay đổi cấu hình AI phải được ghi nhận riêng.

Dữ liệu hồ sơ thử nghiệm có thể phát sinh trong quá trình kiểm thử nhưng không được tự ý thay đổi snapshot pháp luật.

## 4. Quy ước trạng thái

- PASS: Đáp ứng đầy đủ kết quả mong đợi.
- FAIL: Có sai lệch đã được xác nhận so với yêu cầu.
- PARTIAL: Chỉ xác minh được một phần yêu cầu.
- BLOCKED: Không thể hoàn thành do thiếu điều kiện kiểm thử.
- NOT TESTED: Chưa thực hiện kiểm thử.
- N/A: Không áp dụng cho nội dung đang đánh giá.

Kết quả kiểm thử API bổ sung không thay thế kết quả kiểm thử frontend.

## 5. Danh sách 10 ca nghiệm thu

### AT-01 – Tạo hồ sơ khách hàng

**Mức ưu tiên:** High.

**Tiền điều kiện:** Có tài khoản thử nghiệm hợp lệ.

**Dữ liệu thử nghiệm:**

- Tên hồ sơ: SCRUM-51 - Ho so VAT.
- Khách hàng: Cong ty ABC Test.
- Sắc thuế: VAT.
- Năm áp dụng: 2026.

**Các bước thao tác frontend:**

1. Mở website VN Tax Copilot.
2. Chọn VAT tại mục SẮC THUẾ.
3. Chọn 2026 tại mục NĂM ÁP DỤNG.
4. Bấm Tạo hồ sơ mới.
5. Nhập tên hồ sơ.
6. Nhập tên khách hàng.
7. Xác nhận tạo hồ sơ.
8. Kiểm tra hồ sơ xuất hiện trong danh sách.
9. Tải lại trang và tìm lại hồ sơ.

**Kết quả mong đợi:**

- Hồ sơ được tạo thành công.
- Có ID duy nhất.
- Tên hồ sơ, khách hàng và sắc thuế hiển thị chính xác.
- Năm áp dụng được lưu đúng trong backend.
- Hồ sơ vẫn tồn tại sau khi tải lại trang.

**Bằng chứng:** Ảnh giao diện và phản hồi API đã loại bỏ thông tin xác thực.

### AT-02 – Chỉnh sửa hồ sơ

**Mức ưu tiên:** Medium.

**Tiền điều kiện:** Có hồ sơ được tạo tại AT-01.

**Các bước thao tác:**

1. Chọn hồ sơ trong danh sách.
2. Kiểm tra chức năng chỉnh sửa hồ sơ trên frontend.
3. Nếu có, đổi tên hồ sơ thành SCRUM-51 - Ho so VAT da cap nhat.
4. Thay đổi kỳ thuế thành 2025 nếu giao diện hỗ trợ.
5. Lưu thay đổi.
6. Tải lại trang và mở hồ sơ.
7. Đối chiếu thông tin trước và sau khi sửa.

**Kiểm thử bổ sung:**

Nếu frontend chưa hỗ trợ chỉnh sửa, kiểm tra endpoint PATCH hồ sơ và GET hồ sơ thông qua Swagger của cùng bản demo, nếu endpoint được cung cấp.

**Kết quả mong đợi:**

- Thông tin mới được lưu chính xác.
- ID hồ sơ không thay đổi.
- Dữ liệu không mất sau khi tải lại.

**Lưu ý:** Code frontend tại commit nền chưa có chức năng chỉnh sửa hồ sơ. Phải xác minh trên bản demo thực tế và ghi riêng kết quả frontend/API. Không sử dụng bộ lọc năm áp dụng để thay thế thao tác chỉnh sửa hồ sơ.

**Bằng chứng:** Ảnh giao diện và phản hồi API trước/sau khi chỉnh sửa.

### AT-03 – Kiểm tra phân quyền hồ sơ

**Mức ưu tiên:** Critical.

**Tiền điều kiện:** Có hai tài khoản thử nghiệm thuộc hai tenant khác nhau.

**Các bước thao tác:**

1. Mở frontend với cấu hình tài khoản A.
2. Tạo hồ sơ và thực hiện một lượt tra cứu.
3. Ghi lại ID hồ sơ và ID lịch sử.
4. Mở frontend với cấu hình tài khoản B.
5. Tìm hồ sơ của tài khoản A trong danh sách.
6. Kiểm tra dữ liệu lịch sử không xuất hiện ở tài khoản B.
7. Dùng API của cùng bản demo để thử truy cập trực tiếp hồ sơ và lịch sử của A bằng tài khoản B.
8. Kiểm tra quyền xuất Word của tài khoản B đối với lịch sử của A.

**Kết quả mong đợi:**

- Tài khoản B không nhìn thấy hồ sơ của A.
- Backend từ chối truy cập trái quyền.
- Không tiết lộ nội dung hồ sơ, lịch sử hoặc báo cáo Word.

**Lưu ý:** Frontend hiện sử dụng NEXT_PUBLIC_DEV_API_TOKEN. Nếu không có giao diện chuyển tài khoản, sử dụng hai cấu hình frontend từ cùng commit với hai token thử nghiệm khác nhau. Không sử dụng API key của AI làm token đăng nhập frontend.

**Bằng chứng:** Ảnh danh sách hồ sơ và mã HTTP từ các yêu cầu kiểm tra phân quyền.

### AT-04 – Tra cứu pháp luật thuế

**Mức ưu tiên:** High.

**Tiền điều kiện:** Có hồ sơ và snapshot dữ liệu pháp luật phù hợp.

**Các bước thao tác frontend:**

1. Chọn hồ sơ thử nghiệm.
2. Chọn sắc thuế và năm áp dụng phù hợp.
3. Chọn một câu hỏi answerable có căn cứ trong snapshot.
4. Mở mục Nhập tình tiết và dữ kiện vụ việc.
5. Nhập tình tiết giả lập đầy đủ.
6. Chọn nhóm dữ kiện phù hợp nếu cần.
7. Nhập câu hỏi vào ô tra cứu.
8. Bấm Gửi câu hỏi.
9. Kiểm tra trạng thái phản hồi.
10. Kiểm tra nội dung sáu phần và danh sách nguồn.

**Kết quả mong đợi:**

- Yêu cầu được xử lý thành công.
- Truy hồi được nguồn phù hợp.
- Câu trả lời có căn cứ đối với câu hỏi đủ dữ kiện và bằng chứng.
- Các phần kết quả hiển thị đúng cấu trúc.
- Kết quả được đánh dấu dự thảo, chưa thẩm định.
- Không tự khẳng định kết luận thiếu căn cứ.

**Bằng chứng:** Câu hỏi, dữ kiện đầu vào, ảnh kết quả và phản hồi API.

Thực hiện với cả Mock AI và Real AI.

### AT-05 – Kiểm tra bộ lọc sắc thuế và hiệu lực

**Mức ưu tiên:** High.

**Tiền điều kiện:** Snapshot có nguồn với nhãn sắc thuế và thông tin hiệu lực phù hợp để kiểm thử.

**Các bước thao tác frontend:**

1. Chọn hồ sơ thử nghiệm.
2. Chọn VAT và năm 2026.
3. Nhập câu hỏi và dữ kiện phù hợp.
4. Gửi câu hỏi và kiểm tra nguồn trả về.
5. Mở thông tin chi tiết của nguồn.
6. Kiểm tra số hiệu, ngày bắt đầu và ngày hết hiệu lực.
7. Thay đổi năm áp dụng sang 2024 hoặc 2025.
8. Gửi lại câu hỏi với dữ kiện thời gian tương ứng.
9. Thử trường hợp thay đổi sắc thuế.
10. Đối chiếu kết quả với metadata của snapshot và request gửi đến backend.

**Kết quả mong đợi:**

- Request chứa đúng sắc thuế và kỳ thuế đã chọn.
- Nguồn phù hợp với bộ lọc.
- Khoảng hiệu lực phù hợp với kỳ thuế cần tra cứu.
- Không dùng nguồn chưa có hiệu lực hoặc đã hết hiệu lực trong kỳ làm căn cứ áp dụng sai.
- Không khẳng định hiệu lực khi metadata chưa đầy đủ.

**Lưu ý:** Ô tìm văn bản độc lập tại bảng trích dẫn hiện chỉ gửi từ khóa q. Không sử dụng kết quả tìm kiếm độc lập đó để kết luận bộ lọc sắc thuế và kỳ thuế của luồng hỏi đáp hoạt động đúng.

**Bằng chứng:** Ảnh bộ lọc, request tra cứu và thông tin nguồn.

### AT-06 – Kiểm tra tính chính xác của trích dẫn

**Mức ưu tiên:** High.

**Tiền điều kiện:** Có kết quả trả lời kèm căn cứ pháp lý.

**Các bước thao tác frontend:**

1. Mở kết quả tra cứu.
2. Bấm vào trích dẫn gắn với nội dung trả lời.
3. Kiểm tra bảng Trích dẫn pháp lý.
4. Đối chiếu ID nguồn, số hiệu văn bản, Điều, Khoản, Điểm.
5. Kiểm tra phiên bản, trang nguồn và thông tin hiệu lực.
6. Bấm Mở nguồn để kiểm tra văn bản gốc nếu có đường dẫn.
7. Bấm Sao chép và đối chiếu nội dung được sao chép.
8. Đối chiếu từng nhận định cần căn cứ với nội dung nguồn được trích dẫn.

**Kết quả mong đợi:**

- Trích dẫn mở đúng nguồn.
- ID và vị trí điều khoản khớp với snapshot.
- Nội dung hiển thị khớp với nguồn gốc.
- Không có trích dẫn giả hoặc ID không tồn tại.
- Nội dung nguồn thực sự hỗ trợ nhận định được trích dẫn.
- Nguồn ứng viên không bị trình bày như căn cứ đã được thẩm định.

**Bằng chứng:** Ảnh câu trả lời, trích dẫn, nội dung nguồn và bảng đối chiếu.

Kết quả kiểm tra kỹ thuật trích dẫn và mức độ hỗ trợ nhận định phải được ghi riêng. Kết quả Mock AI không thay thế đánh giá nội dung Real AI.

### AT-07 – Thiếu căn cứ và hỏi bổ sung

**Mức ưu tiên:** High.

**Tiền điều kiện:** Có hồ sơ thử nghiệm.

**Kịch bản A – Thiếu dữ kiện:**

1. Chọn hồ sơ và sắc thuế VAT.
2. Nhập câu hỏi: Hàng hóa này áp dụng thuế suất GTGT bao nhiêu?
3. Không nhập tình tiết vụ việc.
4. Bấm Gửi câu hỏi.
5. Kiểm tra trạng thái Cần bổ sung thông tin.
6. Mở mục Bổ sung dữ kiện theo yêu cầu.
7. Chọn nhóm Thuế suất hàng hóa.
8. Nhập thông tin hàng hóa, loại giao dịch và thời điểm giao dịch theo yêu cầu.
9. Kiểm tra câu hỏi gốc, sắc thuế và năm được giữ nguyên.
10. Bấm Gửi câu hỏi.
11. Kiểm tra kết quả sau khi bổ sung.
12. Nếu vẫn cần làm rõ, tải lại trang và kiểm tra chức năng Tiếp tục bổ sung lượt tra cứu gần nhất.

**Kịch bản B – Câu hỏi trap:**

1. Thoát luồng bổ sung bằng Soạn câu hỏi mới nếu cần.
2. Nhập câu hỏi chứa căn cứ pháp luật không tồn tại, ví dụ Điều 999 của Luật 48/2024/QH15.
3. Cung cấp tình tiết thử nghiệm phù hợp để không chỉ kiểm tra lỗi thiếu dữ kiện.
4. Gửi câu hỏi và kiểm tra phản hồi.

**Kết quả mong đợi:**

- Hệ thống hỏi bổ sung khi thiếu dữ kiện.
- Không mất câu hỏi gốc hoặc dữ kiện đã nhập trong luồng bổ sung.
- Không thay đổi hồ sơ, sắc thuế hoặc kỳ thuế của yêu cầu gốc khi gửi lại.
- Kết quả sau bổ sung phù hợp với dữ kiện và bằng chứng thực tế.
- Hệ thống tiếp tục hỏi hoặc từ chối nếu vẫn chưa đủ căn cứ.
- Không bịa điều luật, trích dẫn hoặc kết luận.

**Bằng chứng:** Ảnh trước và sau khi bổ sung, request/response và kết quả câu hỏi trap.

Thực hiện với cả Mock AI và Real AI.

### AT-08 – Lưu và mở lại lịch sử tra cứu

**Mức ưu tiên:** High.

**Tiền điều kiện:** Có hồ sơ với ít nhất một lượt tra cứu.

**Các bước thao tác frontend:**

1. Thực hiện một lượt tra cứu.
2. Kiểm tra mục LỊCH SỬ TRA CỨU TRONG HỒ SƠ.
3. Ghi nhận câu hỏi, kết quả, trạng thái và nguồn.
4. Tải lại trang.
5. Chọn lại hồ sơ.
6. Kiểm tra nội dung lịch sử.
7. Chuyển sang hồ sơ thử nghiệm khác.
8. Kiểm tra lịch sử không bị trộn lẫn.
9. Quay lại hồ sơ ban đầu và đối chiếu dữ liệu.

**Kết quả mong đợi:**

- Lịch sử được lưu đúng hồ sơ.
- Câu hỏi và nội dung kết quả không bị mất.
- Trạng thái, cảnh báo và trích dẫn nhất quán.
- Không trộn lịch sử giữa các hồ sơ.
- Các lượt hỏi bổ sung được lưu và có thể mở lại.

**Bằng chứng:** Ảnh trước/sau khi tải lại và dữ liệu lịch sử từ API.

### AT-09 – Xuất báo cáo Word

**Mức ưu tiên:** High.

**Tiền điều kiện:** Có lượt tra cứu đủ điều kiện xuất Word.

**Các bước thao tác frontend:**

1. Chọn hồ sơ có kết quả tra cứu.
2. Kiểm tra lượt tra cứu mới nhất.
3. Kiểm tra trạng thái thẩm định.
4. Thực hiện phê duyệt nếu bản demo và quy trình yêu cầu hỗ trợ.
5. Bấm Tải báo cáo Word.
6. Kiểm tra file DOCX được tải xuống.
7. Mở file bằng phần mềm đọc Word.
8. Đối chiếu thông tin hồ sơ, câu hỏi và kết quả sáu phần.
9. Đối chiếu trích dẫn, nguồn và cảnh báo.
10. Kiểm tra tiếng Việt và nhãn dự thảo.

**Kết quả mong đợi:**

- File Word được tải xuống và mở thành công.
- Nội dung đúng hồ sơ và lượt tra cứu mới nhất.
- Nội dung, căn cứ và cảnh báo nhất quán với giao diện.
- Tiếng Việt hiển thị chính xác.
- Không trình bày kết quả chưa thẩm định thành kết quả đã được duyệt.
- Không bổ sung kết luận không có bằng chứng.

**Lưu ý:** Code frontend hiện vô hiệu hóa nút Phê duyệt và Từ chối. Không ghi nhận đã phê duyệt nếu chưa có thao tác thực tế. Kiểm tra xuất Word dự thảo theo khả năng của bản demo.

**Bằng chứng:** File DOCX thử nghiệm, ảnh nội dung Word và ảnh giao diện.

### AT-10 – Kiểm thử toàn luồng tích hợp

**Mức ưu tiên:** Critical.

**Tiền điều kiện:** Bản demo tích hợp hoạt động đầy đủ.

**Các bước thao tác frontend:**

1. Mở website với tài khoản thử nghiệm hợp lệ.
2. Chọn sắc thuế và năm áp dụng.
3. Tạo hồ sơ khách hàng mới.
4. Gửi câu hỏi thiếu dữ kiện.
5. Kiểm tra yêu cầu bổ sung thông tin.
6. Bổ sung dữ kiện và gửi lại câu hỏi gốc.
7. Kiểm tra kết quả tra cứu.
8. Mở và đối chiếu trích dẫn pháp lý.
9. Tải lại trang và mở lại lịch sử hồ sơ.
10. Kiểm tra trạng thái thẩm định.
11. Tải báo cáo Word.
12. Mở file và đối chiếu nội dung với kết quả tra cứu.

**Kết quả mong đợi:**

- Các chức năng hoạt động liên tục trên cùng bản demo.
- Dữ liệu nhất quán giữa các bước.
- Không có lỗi làm gián đoạn toàn luồng.
- Luồng bổ sung dữ kiện hoạt động đúng.
- Trích dẫn và lịch sử được lưu chính xác.
- Báo cáo Word phản ánh đúng kết quả tra cứu.

**Bằng chứng:** Ảnh theo từng bước, ID hồ sơ, ID lịch sử và file Word.

Thực hiện riêng toàn luồng với Mock AI và Real AI.

## 6. Bảng tổng hợp kết quả nghiệm thu

| Test ID | Chức năng | Mock AI | Real AI | Bug ID |
|---|---|---|---|---|
| AT-01 | Tạo hồ sơ | NOT TESTED | NOT TESTED | - |
| AT-02 | Chỉnh sửa hồ sơ | NOT TESTED | NOT TESTED | - |
| AT-03 | Phân quyền | NOT TESTED | NOT TESTED | - |
| AT-04 | Hỏi đáp | NOT TESTED | NOT TESTED | - |
| AT-05 | Bộ lọc và hiệu lực | NOT TESTED | NOT TESTED | - |
| AT-06 | Trích dẫn | NOT TESTED | NOT TESTED | - |
| AT-07 | Hỏi bổ sung và thiếu căn cứ | NOT TESTED | NOT TESTED | - |
| AT-08 | Lịch sử | NOT TESTED | NOT TESTED | - |
| AT-09 | Xuất Word | NOT TESTED | NOT TESTED | - |
| AT-10 | Toàn luồng | NOT TESTED | NOT TESTED | - |

Các chức năng không phụ thuộc AI có thể sử dụng chung bằng chứng nếu commit, snapshot và các cấu hình liên quan không thay đổi. Phải ghi rõ bằng chứng được sử dụng chung.

Không coi chế độ tắt AI là Mock AI nếu không có cơ chế giả lập phản hồi được xác nhận.

## 7. Quy định ghi nhận lỗi

Mỗi lỗi được xác nhận cần ghi:

- Bug ID hoặc mã Jira.
- Test ID liên quan.
- Commit và snapshot.
- Chế độ AI.
- Mô tả lỗi.
- Điều kiện và các bước tái hiện.
- Kết quả mong đợi.
- Kết quả thực tế.
- Mức độ ảnh hưởng.
- Bằng chứng.
- Người được phân công xử lý.
- Trạng thái xử lý.
- Commit sửa lỗi.
- Kết quả retest.

### Phân loại mức độ ảnh hưởng

- Critical: Rò rỉ dữ liệu, sai quyền truy cập hoặc lỗi nghiêm trọng làm mất tính an toàn.
- High: Chức năng chính không hoạt động, kết luận hoặc trích dẫn pháp lý sai.
- Medium: Chức năng hoạt động một phần hoặc gây gián đoạn có phương án thay thế.
- Low: Lỗi hiển thị nhỏ, ít ảnh hưởng nghiệp vụ.

Không tự tạo lỗi khi chưa có bằng chứng. Các vấn đề thiếu môi trường, cấu hình hoặc dữ liệu phải được ghi nhận riêng dưới dạng blocker nếu chưa xác nhận là lỗi phần mềm.

## 8. Quy trình retest

1. Xác nhận lỗi đã được xử lý.
2. Ghi commit chứa bản sửa.
3. Xác nhận snapshot và cấu hình kiểm thử.
4. Thực hiện lại các bước tái hiện lỗi.
5. Kiểm tra chức năng liên quan để phát hiện lỗi hồi quy.
6. Lưu bằng chứng và cập nhật trạng thái retest.

Nếu commit hoặc snapshot thay đổi, kết quả cũ phải được giữ riêng. Để xác nhận nghiệm thu cuối cùng trên cùng phiên bản, thực hiện lại bộ 10 ca trên bản demo cuối cùng.

## 9. Tiêu chí hoàn thành

- Bộ 10 ca được bổ sung đầy đủ các bước thao tác frontend.
- Xác định được commit và snapshot của bản demo nghiệm thu.
- Có kết quả thực tế của toàn bộ 10 ca.
- Kết quả Mock AI và Real AI được phân biệt rõ.
- Các lỗi xác nhận được ghi nhận và phân công xử lý.
- Có kết quả retest đối với các lỗi đã được sửa.
- Các trường hợp chưa đủ điều kiện được ghi rõ, không tính là PASS.
- Báo cáo và bằng chứng được bàn giao cho nhóm trưởng xem xét.

## 10. Tài liệu tham chiếu

- docs/integration/SCRUM-42-TEST-PLAN.md.
- docs/integration/SCRUM-42-TEST-REPORT.md.
- frontend/src/app/page.tsx.
- frontend/src/services/api.ts.
- Jira SCRUM-51.

## 11. Trạng thái hiện tại

- Bộ ca kiểm thử: Đã soạn kế hoạch.
- Commit demo: Chưa xác nhận.
- Snapshot demo: Chưa xác nhận.
- Mock AI: Chưa kiểm thử.
- Real AI: Chưa kiểm thử.
- Lỗi phần mềm: Chưa đánh giá.
- Retest: Chưa thực hiện.
- Nghiệm thu chính thức: Chưa thực hiện.

