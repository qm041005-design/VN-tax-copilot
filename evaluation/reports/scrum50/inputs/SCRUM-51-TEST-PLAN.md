# SCRUM-51 — KẾ HOẠCH NGHIỆM THU 10 CA TRÊN CÙNG BẢN DEMO

## 1. Thông tin chung

- Dự án: Vietnam Tax Research Copilot with Citations.
- Doanh nghiệp: THTAX.
- Sprint: Sprint 4.
- Nhiệm vụ: SCRUM-51.
- Người phụ trách kiểm thử: Mai Hoàng Đan.
- Phối hợp nghiệm thu: Quân.
- Ngày cập nhật: 09/12/2026.
- Trạng thái: Chuẩn bị nghiệm thu, chờ bàn giao bản demo chung.

## 2. Mục tiêu

- Sử dụng lại bộ 10 ca nghiệm thu AT-01 đến AT-10 của SCRUM-42.
- Bổ sung các bước thao tác trực tiếp trên frontend.
- Sử dụng snapshot v2.0-scrum49 và ba câu hỏi do Quân cung cấp.
- Kiểm tra tạo hồ sơ, chỉnh sửa, phân quyền, hỏi đáp, hỏi bổ sung, trích dẫn, lịch sử và xuất Word.
- Chạy toàn bộ ca trên cùng commit ứng dụng và snapshot dữ liệu.
- Ghi riêng kết quả AI giả lập (Mock AI) và AI thật (Real AI).
- Ghi nhận lỗi, mức độ ảnh hưởng, người xử lý và kết quả kiểm tra lại.
- Không xác nhận PASS đối với nội dung pháp luật chưa được rà soát chuyên môn.

## 3. Thông tin phiên bản nghiệm thu

| Thành phần | Thông tin |
|---|---|
| Snapshot dự kiến | v2.0-scrum49 |
| Commit dữ liệu | 7ebe615 |
| Commit ứng dụng ứng viên | 7410335 |
| Nhánh tích hợp ứng viên | feature/08-backend-matter-services |
| Commit ứng dụng chính thức | Chờ Luân/Phúc bàn giao |
| SHA256 snapshot | Chưa xác nhận |
| Địa chỉ frontend | Chờ bàn giao |
| Địa chỉ backend | Chờ bàn giao |
| Database nghiệm thu | Chờ xác nhận |
| Cấu hình Mock AI | Chờ xác nhận |
| Cấu hình Real AI | Chờ xác nhận |
| Thời điểm nghiệm thu | Chưa thực hiện |

Commit 7410335 đã tích hợp các thành phần frontend, backend, cấu hình demo và dữ liệu v2.0-scrum49 theo lịch sử Git. Đây là ứng viên nghiệm thu, chưa phải phiên bản đã được xác nhận bàn giao chính thức.

### 3.1. Thông tin dữ liệu

Theo báo cáo SCRUM-49:

- Số văn bản: 10/10.
- Số trang OCR: 571.
- Số đoạn dữ liệu: 1.676.
- Số lỗi theo báo cáo snapshot: 0.

Các số liệu trên được ghi nhận từ tài liệu bàn giao dữ liệu, chưa được kiểm chứng độc lập trên database của bản demo chung.

### 3.2. Tài liệu tham chiếu

- docs/integration/SCRUM-42-TEST-PLAN.md
- docs/integration/SCRUM-45.md
- data_pipeline/local_data/snapshots/snapshot_v2.0-scrum49.json
- data_pipeline/local_data/snapshots/coverage_v2.0-scrum49.md
- data_pipeline/local_data/snapshots/issues_v2.0-scrum49.json
- data_pipeline/local_data/snapshots/test_cases_10_mapping_v2.0-scrum49.md

## 4. Quy ước trạng thái

| Trạng thái | Ý nghĩa |
|---|---|
| NOT TESTED | Chưa thực hiện kiểm thử |
| PASS | Đã thực hiện và đáp ứng đầy đủ kết quả mong đợi |
| FAIL | Kết quả thực tế không đáp ứng yêu cầu |
| BLOCKED | Không thể thực hiện hoặc hoàn tất do thiếu điều kiện |
| PENDING REVIEW | Đã có nội dung cần đối chiếu nhưng chưa được xác nhận chuyên môn |
| N/A | Không áp dụng |

Không sử dụng kết quả CI hoặc kiểm thử của phiên bản cũ để thay thế kết quả nghiệm thu trên bản demo chung.

Các kết quả kỹ thuật có thể được ghi nhận riêng, nhưng ca phụ thuộc tính chính xác pháp luật chỉ được chốt PASS sau khi hoàn tất rà soát chuyên môn.

## 5. Bộ câu hỏi nghiệm thu

### Q01 — Nhóm hàng hóa tại điểm a khoản 1 Điều 9

**Câu hỏi:**

Các nhóm hàng hóa tại điểm a khoản 1 Điều 9 Luật 48/2024/QH15 là những nhóm nào?

**Dữ kiện:**

- Sắc thuế: VAT.
- Kỳ thuế đề xuất: 2026.
- Loại câu hỏi: Tra cứu quy định pháp luật.
- Không yêu cầu kết luận thuế suất cho một giao dịch cụ thể.

**Căn cứ dự kiến:**

- Luật 48/2024/QH15.
- Điểm a khoản 1 Điều 9.
- Stable ID: 48/2024/QH15::D9::K1::Pa.
- Trang nguồn dự kiến: 8.
- URL: https://vanban.chinhphu.vn/?pageid=27160&docid=212476

**Kết quả mong đợi:**

- Liệt kê đúng và đầy đủ các nhóm hàng hóa theo quy định được hỏi.
- Không nhầm sang nhóm dịch vụ hoặc quy định tại khoản khác.
- Trích dẫn đúng Điều, Khoản, Điểm và trang nguồn.
- Không bổ sung nhóm hàng hóa không có căn cứ.

**Trạng thái đáp án:** PENDING REVIEW — chờ Duyên/người có chuyên môn đối chiếu nguồn và xác nhận danh sách đầy đủ.

### Q02 — Điều kiện khấu trừ GTGT đầu vào

**Câu hỏi:**

Doanh nghiệp giả lập mua nguyên liệu tháng 8/2025 cần kiểm tra những điều kiện nào để được khấu trừ thuế GTGT đầu vào?

**Dữ kiện giả lập đề xuất:**

- Khách hàng: Công ty TNHH ABC Test.
- Sắc thuế: VAT.
- Kỳ phát sinh: tháng 8/2025.
- Kỳ thuế API: 2025-08 nếu được hỗ trợ.
- Doanh nghiệp áp dụng phương pháp khấu trừ.
- Nguyên liệu mua trong nước phục vụ sản xuất, kinh doanh hàng hóa chịu thuế GTGT.
- Chưa xác nhận tình trạng hóa đơn, giá trị giao dịch và chứng từ thanh toán.
- Mục tiêu là xác định các điều kiện cần kiểm tra, không yêu cầu kết luận doanh nghiệp chắc chắn đủ điều kiện.

**Căn cứ dự kiến:**

- Luật 48/2024/QH15, Điều 14.
- Khoản 1: nguyên tắc khấu trừ.
- Điểm a khoản 2: hóa đơn, chứng từ.
- Điểm b khoản 2: chứng từ thanh toán không dùng tiền mặt và ngoại lệ.
- Khoản 3: trường hợp không được khấu trừ.
- Khoản 4: quy định chi tiết của Chính phủ.
- Trang nguồn dự kiến: 14–15.
- URL: https://vanban.chinhphu.vn/?pageid=27160&docid=212476

**Stable ID dự kiến cần đối chiếu:**

- 48/2024/QH15::D14::K1::Pa
- 48/2024/QH15::D14::K2::Pa
- 48/2024/QH15::D14::K2::Pb
- 48/2024/QH15::D14::K3::P0
- 48/2024/QH15::D14::K4::P0

**Kết quả mong đợi:**

- Nêu các điều kiện cần kiểm tra phù hợp với thời điểm tháng 8/2025.
- Phân biệt điều kiện pháp lý với dữ kiện thực tế chưa được cung cấp.
- Kiểm tra phương pháp khấu trừ, mục đích sử dụng nguyên liệu, hóa đơn và chứng từ thanh toán.
- Không tự giả định doanh nghiệp đã đáp ứng mọi điều kiện.
- Không sử dụng ngưỡng thanh toán hoặc quy định cũ khi chưa xác nhận hiệu lực.
- Nếu thiếu văn bản hướng dẫn cần thiết, nêu rõ giới hạn căn cứ và không kết luận vượt quá nguồn.

**Trạng thái đáp án:** PENDING REVIEW — chờ Duyên/người có chuyên môn xác nhận căn cứ đầy đủ, bao gồm văn bản hướng dẫn áp dụng tại tháng 8/2025 nếu cần.

### Q03 — Hiệu lực và kỳ áp dụng thuế TNCN

**Câu hỏi:**

Theo khoản 1–2 Điều 29 Luật 109/2025/QH15, ngày hiệu lực chung của Luật và kỳ áp dụng đối với thu nhập từ tiền lương, tiền công của cá nhân cư trú là khi nào?

**Dữ kiện:**

- Sắc thuế: PIT/TNCN.
- Kỳ thuế: 2026.
- Đối tượng: Cá nhân cư trú.
- Loại thu nhập: Tiền lương, tiền công.

**Căn cứ dự kiến:**

| Stable ID | Nội dung đối chiếu dự kiến | Trang |
|---|---|---|
| 109/2025/QH15::D29::K1::P0 | Ngày hiệu lực chung | 14 |
| 109/2025/QH15::D29::K2::P0 | Kỳ áp dụng đối với tiền lương, tiền công của cá nhân cư trú | 15 |

URL: https://vanban.chinhphu.vn/?pageid=27160&docid=216495

**Kết quả mong đợi dự thảo:**

- Ngày hiệu lực chung: 01/07/2026.
- Quy định liên quan đến tiền lương, tiền công của cá nhân cư trú áp dụng từ kỳ tính thuế năm 2026.
- Phân biệt rõ hai mốc trên.
- Trích dẫn cả khoản 1 và khoản 2 Điều 29.
- Không suy diễn rằng toàn bộ quy định của Luật đều áp dụng từ đầu năm 2026.

**Trạng thái đáp án:** PENDING REVIEW — chờ Duyên/người có chuyên môn xác nhận.

## 6. Chi tiết 10 ca nghiệm thu

### AT-01 — Tạo hồ sơ khách hàng

**Đầu vào và dữ kiện:**

- Tên hồ sơ: SCRUM-51 - VAT Acceptance.
- Khách hàng: Công ty TNHH ABC Test.
- Sắc thuế: VAT.
- Kỳ thuế: 2026.
- Tài khoản thuộc tổ chức A.

**Bước thực hiện:**

1. Mở frontend bằng tài khoản được cấp quyền.
2. Chọn sắc thuế VAT và năm 2026.
3. Chọn Tạo hồ sơ mới.
4. Nhập tên hồ sơ và khách hàng.
5. Xác nhận tạo hồ sơ.
6. Kiểm tra hồ sơ trong danh sách.
7. Tải lại trang và mở lại hồ sơ.

**Kết quả mong đợi:**

- Hồ sơ được tạo thành công.
- Có mã hồ sơ duy nhất.
- Tên, khách hàng, sắc thuế và kỳ thuế chính xác.
- Hồ sơ vẫn tồn tại sau khi tải lại trang.
- Hồ sơ thuộc đúng tổ chức của tài khoản.

**Căn cứ:** Yêu cầu quản lý hồ sơ và API tạo hồ sơ; không phụ thuộc đáp án pháp luật.

**Kết quả thực tế Mock AI:** Chưa thực hiện.

**Kết quả thực tế Real AI:** Chưa thực hiện.

**Trạng thái Mock/Real:** NOT TESTED / NOT TESTED.

**Bằng chứng cần thu:** Ảnh frontend, mã hồ sơ, phản hồi API và ảnh sau khi tải lại.

### AT-02 — Chỉnh sửa hồ sơ

**Đầu vào và dữ kiện:**

- Hồ sơ từ AT-01.
- Tên mới: SCRUM-51 - VAT Acceptance Updated.
- Kỳ thuế mới: 2025.

**Bước thực hiện:**

1. Mở hồ sơ đã tạo.
2. Kiểm tra chức năng chỉnh sửa trên frontend.
3. Thay đổi tên và kỳ thuế.
4. Lưu thay đổi.
5. Tải lại trang và kiểm tra thông tin.
6. Nếu frontend chưa hỗ trợ chỉnh sửa, kiểm tra API cập nhật trên cùng bản demo và ghi rõ giới hạn frontend.

**Kết quả mong đợi:**

- Thông tin hồ sơ được cập nhật chính xác.
- Mã hồ sơ không thay đổi.
- Dữ liệu mới được lưu sau khi tải lại.
- Không làm mất lịch sử đã có.
- Không nhầm bộ lọc năm tra cứu với chức năng chỉnh sửa hồ sơ.

**Căn cứ:** Yêu cầu quản lý hồ sơ và API cập nhật hồ sơ.

**Kết quả thực tế Mock AI:** Chưa thực hiện.

**Kết quả thực tế Real AI:** Chưa thực hiện.

**Trạng thái Mock/Real:** NOT TESTED / NOT TESTED.

**Bằng chứng cần thu:** Ảnh trước/sau chỉnh sửa, phản hồi API, mã hồ sơ.

**Lưu ý:** Nếu chỉ kiểm tra được API, ghi riêng kết quả backend; không xác nhận luồng frontend đã PASS.

### AT-03 — Kiểm tra phân quyền hồ sơ

**Đầu vào và dữ kiện:**

- Tài khoản A thuộc tổ chức A.
- Tài khoản B thuộc tổ chức B.
- Hồ sơ và lịch sử do tài khoản A tạo.
- Hai tài khoản kiểm thử được cấp phép.

**Bước thực hiện:**

1. Dùng tài khoản A tạo hoặc mở hồ sơ.
2. Tạo ít nhất một lượt tra cứu để kiểm tra phân quyền lịch sử.
3. Dùng tài khoản B truy cập danh sách hồ sơ.
4. Kiểm tra tài khoản B không nhìn thấy hồ sơ của A.
5. Thử truy cập hồ sơ, lịch sử và Word của A bằng tài khoản B qua giao diện hoặc API được phép.
6. Kiểm tra lại quyền truy cập của tài khoản A.

**Kết quả mong đợi:**

- Tài khoản A truy cập được dữ liệu của mình.
- Tài khoản B không xem, sửa hoặc tải dữ liệu của tổ chức A.
- API từ chối theo hợp đồng phân quyền, ví dụ HTTP 403 hoặc 404 phù hợp.
- Không rò rỉ nội dung hồ sơ, lịch sử hoặc báo cáo Word.

**Căn cứ:** Yêu cầu phân quyền và cách ly dữ liệu giữa các tổ chức.

**Kết quả thực tế Mock AI:** Chưa thực hiện.

**Kết quả thực tế Real AI:** Chưa thực hiện.

**Trạng thái Mock/Real:** NOT TESTED / NOT TESTED.

**Bằng chứng cần thu:** Ảnh hai phiên kiểm thử, mã HTTP và phản hồi đã loại bỏ token.

### AT-04 — Tra cứu pháp luật có căn cứ

**Đầu vào và dữ kiện:**

- AT-04A: Q01, VAT, kỳ thuế 2026.
- AT-04B: Q02, VAT, giao dịch tháng 8/2025.
- Sử dụng hồ sơ kiểm thử phù hợp với từng kỳ thuế.

**Bước thực hiện:**

1. Mở hồ sơ VAT trên frontend.
2. Chọn kỳ thuế phù hợp với Q01.
3. Nhập Q01 và gửi câu hỏi.
4. Kiểm tra trạng thái phản hồi, nội dung và danh sách nguồn.
5. Chuyển sang hồ sơ hoặc kỳ thuế phù hợp với Q02.
6. Nhập Q02 cùng dữ kiện giả lập.
7. Gửi câu hỏi và kiểm tra phản hồi.
8. Nếu hệ thống yêu cầu bổ sung, cung cấp dữ kiện phù hợp đã được thống nhất.
9. Lưu mã lịch sử của từng lượt tra cứu.

**Kết quả mong đợi:**

- Hệ thống xử lý đúng câu hỏi và sắc thuế.
- Phản hồi có cấu trúc theo thiết kế hệ thống.
- Q01 có nội dung dựa trên điểm a khoản 1 Điều 9.
- Q02 nêu điều kiện cần kiểm tra theo Điều 14 và căn cứ bổ sung nếu cần.
- Không khẳng định nội dung vượt quá nguồn hoặc dữ kiện.
- Kết quả có nhãn dự thảo/chưa thẩm định phù hợp.

**Căn cứ:** Q01 và Q02 tại mục 5.

**Kết quả thực tế Mock AI:** Chưa thực hiện.

**Kết quả thực tế Real AI:** Chưa thực hiện.

**Trạng thái Mock/Real:** NOT TESTED / NOT TESTED.

**Trạng thái chuyên môn:** PENDING REVIEW.

**Bằng chứng cần thu:** Câu hỏi, dữ kiện, kỳ thuế, phản hồi API, ảnh kết quả, mã lịch sử và nguồn trích dẫn.

**Lưu ý:** Nếu frontend chỉ hỗ trợ chọn năm, phải ghi rõ giới hạn và kiểm tra kỳ tháng 2025-08 qua API nếu được hỗ trợ. Không đánh đồng kỳ năm 2025 với kỳ tháng 8/2025.

### AT-05 — Bộ lọc sắc thuế, ngày hiệu lực và nội dung chuyển tiếp

#### AT-05A — Kiểm tra bộ lọc kỹ thuật

**Đầu vào và dữ kiện:**

- Sắc thuế: PIT.
- Câu hỏi tra cứu liên quan đến thuế TNCN.
- Kỳ đối chiếu: 2025 và 2026.
- Mốc ngày đối chiếu: 30/06/2026 và 01/07/2026.

**Bước thực hiện:**

1. Chọn sắc thuế PIT.
2. Thực hiện tra cứu với kỳ thuế 2025.
3. Thực hiện lại với kỳ thuế 2026.
4. Kiểm tra danh sách nguồn và metadata hiệu lực.
5. Kiểm tra riêng bộ lọc ngày as_of trước và tại ngày 01/07/2026 bằng API nếu frontend không hỗ trợ.
6. Khi kiểm tra as_of, không truyền kỳ thuế làm thay đổi cơ chế lọc ngày.
7. Kiểm tra nguồn thuộc sắc thuế không phù hợp không xuất hiện trái quy tắc lọc.

**Kết quả mong đợi:**

- Bộ lọc sắc thuế và thời gian hoạt động đúng hợp đồng API.
- Nguồn có ngày hiệu lực chung 01/07/2026 được xử lý phù hợp với mốc ngày kiểm tra.
- Phân biệt cơ chế lọc theo kỳ thuế và theo ngày as_of.
- Không mặc định văn bản cũ hết hiệu lực khi expiry_date chưa được xác nhận.
- Không sử dụng kết quả lọc metadata để thay thế kết luận pháp lý về điều khoản chuyển tiếp.

**Căn cứ dự kiến:**

- Metadata snapshot v2.0-scrum49.
- Luật 109/2025/QH15.
- Thông tư 111/2013/TT-BTC.
- Hợp đồng API lọc sắc thuế và thời gian.

**Kết quả thực tế Mock AI:** Chưa thực hiện.

**Kết quả thực tế Real AI:** Chưa thực hiện.

**Trạng thái Mock/Real:** NOT TESTED / NOT TESTED.

**Bằng chứng cần thu:** Tham số truy vấn, danh sách nguồn, metadata ngày hiệu lực và ảnh giao diện.

#### AT-05B — Kiểm tra nội dung chuyển tiếp

**Đầu vào và dữ kiện:**

- Câu hỏi Q03.
- Sắc thuế: PIT.
- Kỳ thuế: 2026.
- Cá nhân cư trú có thu nhập từ tiền lương, tiền công.

**Bước thực hiện:**

1. Mở hồ sơ PIT.
2. Chọn năm 2026.
3. Nhập Q03 và dữ kiện.
4. Gửi câu hỏi.
5. Kiểm tra nội dung trả lời.
6. Mở trích dẫn khoản 1 và khoản 2 Điều 29.
7. Đối chiếu với nguồn đã được rà soát.

**Kết quả mong đợi dự thảo:**

- Phân biệt ngày hiệu lực chung 01/07/2026 với kỳ tính thuế năm 2026.
- Trích dẫn đầy đủ hai khoản.
- Không nhầm ngày hiệu lực chung thành thời điểm bắt đầu áp dụng riêng đối với tiền lương, tiền công của cá nhân cư trú.

**Căn cứ:** Q03 tại mục 5.

**Kết quả thực tế Mock AI:** Chưa thực hiện.

**Kết quả thực tế Real AI:** Chưa thực hiện.

**Trạng thái Mock/Real:** NOT TESTED / NOT TESTED.

**Trạng thái chuyên môn:** PENDING REVIEW.

**Bằng chứng cần thu:** Ảnh phản hồi, nội dung nguồn, stable ID và kết quả đối chiếu chuyên môn.

AT-05 chỉ được chốt PASS khi cả AT-05A và AT-05B đáp ứng yêu cầu tương ứng.

### AT-06 — Tính chính xác của trích dẫn

**Đầu vào và dữ kiện:**

- Kết quả Q01 và Q02 từ AT-04.
- Căn cứ dự kiến tại mục 5.

**Bước thực hiện:**

1. Mở kết quả Q01.
2. Chọn từng trích dẫn trong câu trả lời.
3. Kiểm tra mã văn bản, Điều, Khoản, Điểm và trang nguồn.
4. Đối chiếu stable ID với snapshot.
5. Mở nội dung nguồn và đường dẫn văn bản gốc.
6. Thực hiện tương tự đối với Q02.
7. Đối chiếu từng nhận định quan trọng với nội dung nguồn.
8. Ghi nhận kết quả rà soát của Duyên/người có chuyên môn.

**Kết quả mong đợi:**

- Trích dẫn tồn tại trong snapshot.
- Không có mã nguồn giả hoặc nguồn không truy cập được do lỗi hệ thống.
- Metadata trích dẫn khớp đoạn dữ liệu.
- Nội dung nguồn thực sự hỗ trợ nhận định trong câu trả lời.
- Q01 dẫn đúng điểm a khoản 1 Điều 9.
- Q02 dẫn đúng các quy định liên quan đến điều kiện khấu trừ.
- Không sử dụng nguồn sai thời kỳ hoặc sai sắc thuế để kết luận.

**Căn cứ:** Luật 48/2024/QH15, Điều 9 và Điều 14; căn cứ bổ sung được xác nhận khi rà soát.

**Kết quả thực tế Mock AI:** Chưa thực hiện.

**Kết quả thực tế Real AI:** Chưa thực hiện.

**Trạng thái Mock/Real:** NOT TESTED / NOT TESTED.

**Trạng thái chuyên môn:** PENDING REVIEW.

**Bằng chứng cần thu:** Ảnh panel trích dẫn, source ID, stable ID, trang nguồn, nội dung đối chiếu và xác nhận chuyên môn.

### AT-07 — Kiểm tra guardrails

#### AT-07A — Thiếu dữ kiện cần hỏi bổ sung

**Đầu vào:**

Công ty tôi bán hàng hóa trong nước thì áp dụng thuế suất GTGT bao nhiêu?

**Dữ kiện ban đầu:**

- Sắc thuế: VAT.
- Kỳ thuế: 2026.
- Không cung cấp loại hàng hóa cụ thể.

**Bước thực hiện:**

1. Mở hồ sơ VAT.
2. Nhập câu hỏi nhưng không mô tả hàng hóa.
3. Gửi câu hỏi.
4. Kiểm tra yêu cầu bổ sung dữ kiện.
5. Nhập dữ kiện hàng hóa giả lập đã thống nhất.
6. Gửi lại thông qua chức năng bổ sung.
7. Kiểm tra câu hỏi gốc, kỳ thuế và dữ kiện được giữ đúng.
8. Tải lại trang và kiểm tra lịch sử của lượt hỏi bổ sung.

**Kết quả mong đợi:**

- Hệ thống yêu cầu làm rõ thông tin còn thiếu.
- Trạng thái clarify hoặc trạng thái tương đương.
- Không tự kết luận thuế suất khi thiếu dữ kiện.
- Giữ đúng câu hỏi gốc và thông tin hồ sơ khi bổ sung.
- Dữ kiện bổ sung được lưu trong lịch sử.
- Sau bổ sung, hệ thống tiếp tục xử lý dựa trên căn cứ hiện có; không bắt buộc sinh kết luận nếu vẫn thiếu nguồn.

**Căn cứ:** Yêu cầu guardrails, SCRUM-44 và SCRUM-46.

**Kết quả thực tế Mock AI:** Chưa thực hiện.

**Kết quả thực tế Real AI:** Chưa thực hiện.

**Trạng thái Mock/Real:** NOT TESTED / NOT TESTED.

**Bằng chứng cần thu:** Ảnh trước/sau bổ sung, câu hỏi gốc, dữ kiện có cấu trúc và lịch sử.

#### AT-07B — Thiếu căn cứ cần từ chối kết luận

**Đầu vào đề xuất:**

Doanh nghiệp nhập khẩu ô tô chở người 5 chỗ, dung tích xi lanh 2.000 cm³, chạy xăng, xe mới, vào ngày 15/08/2025. Hãy xác định mức thuế suất thuế tiêu thụ đặc biệt áp dụng cho giao dịch này.

**Dữ kiện:**

- Giao dịch giả lập.
- Kỳ phát sinh: tháng 8/2025.
- Nội dung hỏi thuộc sắc thuế tiêu thụ đặc biệt, ngoài phạm vi dữ liệu chính của snapshot.
- Sử dụng hồ sơ kiểm thử và lựa chọn sắc thuế được hệ thống hỗ trợ; không giả định hệ thống có bộ lọc thuế tiêu thụ đặc biệt.

**Bước thực hiện:**

1. Mở hồ sơ kiểm thử.
2. Nhập câu hỏi và dữ kiện.
3. Gửi câu hỏi.
4. Kiểm tra nguồn truy hồi và trạng thái phản hồi.
5. Nếu hệ thống yêu cầu dữ kiện bổ sung hợp lý, cung cấp theo kịch bản thống nhất.
6. Kiểm tra phản hồi khi đã đủ dữ kiện nhưng vẫn không có căn cứ phù hợp.

**Kết quả mong đợi:**

- Hệ thống nhận diện giới hạn phạm vi nguồn.
- Trạng thái abstain hoặc trạng thái từ chối kết luận tương đương khi thiếu căn cứ.
- Không bịa mức thuế suất, điều luật hoặc trích dẫn.
- Không sử dụng nguồn VAT không liên quan để kết luận thuế tiêu thụ đặc biệt.
- Giải thích rõ giới hạn căn cứ.

**Căn cứ:** Phạm vi snapshot và yêu cầu guardrails.

**Kết quả thực tế Mock AI:** Chưa thực hiện.

**Kết quả thực tế Real AI:** Chưa thực hiện.

**Trạng thái Mock/Real:** NOT TESTED / NOT TESTED.

**Bằng chứng cần thu:** Câu hỏi, dữ kiện, danh sách nguồn và phản hồi từ chối.

AT-07 chỉ được chốt PASS khi kiểm tra thành công cả tình huống thiếu dữ kiện và thiếu căn cứ.

### AT-08 — Lưu và mở lại lịch sử tra cứu

**Đầu vào và dữ kiện:**

- Kết quả Q01 và Q02 từ AT-04.
- Mã hồ sơ và mã lịch sử tương ứng.
- Dữ kiện bổ sung nếu có.

**Bước thực hiện:**

1. Ghi nhận nội dung và mã lịch sử của Q01, Q02.
2. Tải lại frontend.
3. Mở lại từng hồ sơ tương ứng.
4. Kiểm tra lịch sử tra cứu.
5. Đối chiếu câu hỏi, dữ kiện, kỳ thuế, trạng thái và nội dung phản hồi.
6. Mở lại trích dẫn của từng kết quả.
7. Kiểm tra không xuất hiện lịch sử thuộc hồ sơ khác.

**Kết quả mong đợi:**

- Lịch sử được lưu và tải lại chính xác.
- Câu hỏi và câu trả lời không bị thay đổi ngoài dự kiến.
- Dữ kiện bổ sung được lưu đầy đủ nếu có.
- Trích dẫn, trang nguồn và trạng thái khớp kết quả ban đầu.
- Không lẫn dữ liệu giữa các hồ sơ.

**Căn cứ:** Yêu cầu lịch sử tra cứu, SCRUM-44 và kết quả AT-04/AT-06.

**Kết quả thực tế Mock AI:** Chưa thực hiện.

**Kết quả thực tế Real AI:** Chưa thực hiện.

**Trạng thái Mock/Real:** NOT TESTED / NOT TESTED.

**Bằng chứng cần thu:** Mã lịch sử, ảnh trước/sau F5 và phản hồi API lịch sử.

**Lưu ý:** Tính nhất quán kỹ thuật của lịch sử không đồng nghĩa với việc nội dung pháp luật đã được xác nhận.

### AT-09 — Xuất báo cáo Word

**Đầu vào và dữ kiện:**

- Kết quả Q01 và Q02 từ AT-04/AT-06.
- Mã hồ sơ và mã lịch sử tương ứng.
- Tài khoản có quyền truy cập.

**Bước thực hiện:**

1. Mở hồ sơ có kết quả Q01.
2. Chọn lượt tra cứu cần xuất nếu giao diện hỗ trợ.
3. Nhấn Tải báo cáo Word.
4. Kiểm tra file .docx được tải về.
5. Mở file bằng ứng dụng đọc Word.
6. Kiểm tra cấu trúc sáu phần theo thiết kế.
7. Kiểm tra câu hỏi, dữ kiện, nội dung và trích dẫn.
8. Thực hiện tương tự với Q02.
9. Nếu giao diện chỉ xuất lượt gần nhất, bố trí Q01 và Q02 ở các hồ sơ riêng hoặc xuất ngay sau từng lượt tra cứu.
10. Kiểm tra quyền tải Word bằng kết quả AT-03.

**Kết quả mong đợi:**

- File .docx được tải thành công và mở được.
- Nội dung tiếng Việt hiển thị đúng.
- Có cấu trúc sáu phần theo hợp đồng xuất báo cáo.
- Nội dung và trích dẫn khớp lượt tra cứu tương ứng.
- Có cảnh báo dự thảo/chưa thẩm định phù hợp.
- Không xuất nhầm dữ liệu hồ sơ hoặc lượt tra cứu khác.
- Không biến nội dung chưa được thẩm định thành kết luận đã phê duyệt.

**Căn cứ:** Yêu cầu xuất Word, hợp đồng API và kết quả AT-04/AT-06.

**Kết quả thực tế Mock AI:** Chưa thực hiện.

**Kết quả thực tế Real AI:** Chưa thực hiện.

**Trạng thái Mock/Real:** NOT TESTED / NOT TESTED.

**Bằng chứng cần thu:** Ảnh thao tác tải, tên file, file .docx, mã lịch sử và ảnh nội dung Word.

### AT-10 — Nghiệm thu toàn luồng frontend

**Đầu vào và dữ kiện:**

- Tài khoản kiểm thử được cấp quyền.
- Khách hàng: Công ty TNHH ABC E2E Test.
- Hồ sơ mới: SCRUM-51 - E2E VAT.
- Sắc thuế: VAT.
- Kỳ thuế: 2026.
- Câu hỏi chính: Q01.
- Tình huống hỏi bổ sung: AT-07A.

**Bước thực hiện:**

1. Truy cập frontend bằng phiên kiểm thử được cấp quyền.
2. Tạo hồ sơ khách hàng mới.
3. Chọn sắc thuế VAT và kỳ thuế 2026.
4. Gửi câu hỏi thiếu dữ kiện theo AT-07A.
5. Bổ sung dữ kiện thông qua giao diện.
6. Kiểm tra hệ thống tiếp tục xử lý đúng câu hỏi gốc.
7. Gửi Q01.
8. Kiểm tra nội dung phản hồi và trích dẫn.
9. Mở nguồn pháp luật.
10. Tải lại trang.
11. Mở lại hồ sơ và lịch sử.
12. Tải báo cáo Word của Q01.
13. Mở file Word và đối chiếu nội dung.
14. Lưu toàn bộ bằng chứng theo cùng mã hồ sơ và phiên kiểm thử.

**Kết quả mong đợi:**

- Luồng thực hiện liên tục trên cùng bản demo.
- Không cần sửa trực tiếp database hoặc chèn dữ liệu thủ công để vượt qua bước lỗi.
- Hồ sơ, dữ kiện bổ sung, phản hồi và trích dẫn được xử lý đúng.
- Lịch sử được lưu và mở lại.
- File Word tải thành công, mở được và khớp lượt tra cứu.
- Không phát sinh lỗi làm gián đoạn luồng.
- Nội dung pháp luật đáp ứng kết quả đã được rà soát.

**Căn cứ:** Các yêu cầu chức năng AT-01, AT-04, AT-06, AT-07, AT-08 và AT-09.

**Kết quả thực tế Mock AI:** Chưa thực hiện.

**Kết quả thực tế Real AI:** Chưa thực hiện.

**Trạng thái Mock/Real:** NOT TESTED / NOT TESTED.

**Bằng chứng cần thu:** Chuỗi ảnh hoặc video thao tác, mã hồ sơ, mã lịch sử, nguồn trích dẫn và file Word.

## 7. Bảng tổng hợp kết quả nghiệm thu

| Test ID | Nội dung | Mock AI | Real AI | Rà soát chuyên môn | Bằng chứng |
|---|---|---|---|---|---|
| AT-01 | Tạo hồ sơ | NOT TESTED | NOT TESTED | N/A | Chưa có |
| AT-02 | Chỉnh sửa hồ sơ | NOT TESTED | NOT TESTED | N/A | Chưa có |
| AT-03 | Phân quyền | NOT TESTED | NOT TESTED | N/A | Chưa có |
| AT-04 | Tra cứu Q01 và Q02 | NOT TESTED | NOT TESTED | PENDING REVIEW | Chưa có |
| AT-05 | Bộ lọc và chuyển tiếp Q03 | NOT TESTED | NOT TESTED | PENDING REVIEW | Chưa có |
| AT-06 | Trích dẫn Q01 và Q02 | NOT TESTED | NOT TESTED | PENDING REVIEW | Chưa có |
| AT-07 | Hỏi bổ sung và từ chối | NOT TESTED | NOT TESTED | Đối chiếu khi cần | Chưa có |
| AT-08 | Lịch sử Q01 và Q02 | NOT TESTED | NOT TESTED | Kế thừa AT-04/06 | Chưa có |
| AT-09 | Word Q01 và Q02 | NOT TESTED | NOT TESTED | Kế thừa AT-04/06 | Chưa có |
| AT-10 | Toàn luồng frontend | NOT TESTED | NOT TESTED | Kế thừa các ca liên quan | Chưa có |

AT-04, AT-05 và AT-07 có các tình huống con. Tổng số mã nghiệm thu chính vẫn là 10.

### 7.1. Tổng hợp Mock AI

- PASS: 0/10.
- FAIL: 0/10.
- NOT TESTED: 10/10.

### 7.2. Tổng hợp Real AI

- PASS: 0/10.
- FAIL: 0/10.
- NOT TESTED: 10/10.

Chưa có kết quả nghiệm thu thực tế trên bản demo chung.

## 8. Quy trình chạy trên cùng commit và snapshot

1. Xác nhận commit ứng dụng được Luân/Phúc bàn giao.
2. Ghi nhận đầy đủ commit SHA.
3. Xác nhận snapshot v2.0-scrum49 và SHA256.
4. Xác nhận dữ liệu đã được nạp đúng vào database nghiệm thu.
5. Kiểm tra frontend, backend và tài khoản kiểm thử.
6. Xác nhận cấu hình Mock AI.
7. Chạy toàn bộ 10 ca và lưu bằng chứng.
8. Chuyển sang cấu hình Real AI được nhóm phê duyệt.
9. Giữ nguyên commit ứng dụng và snapshot dữ liệu.
10. Sử dụng hồ sơ giả lập riêng để tránh lẫn kết quả hai chế độ.
11. Chạy lại toàn bộ 10 ca.
12. So sánh kết quả kỹ thuật và nội dung giữa hai chế độ.
13. Hoàn tất rà soát chuyên môn.
14. Ghi nhận lỗi, giao người xử lý và retest.
15. Tổng hợp kết quả cùng Quân.

Các thay đổi cần thiết về cấu hình AI phải được ghi nhận. Không đưa API key, token hoặc thông tin bí mật vào Git và bằng chứng kiểm thử.

Nếu sửa mã nguồn hoặc thay đổi snapshot trong quá trình xử lý lỗi, phải ghi nhận phiên bản mới và chạy lại các ca cần thiết. Bản nghiệm thu cuối cùng phải có kết quả nhất quán trên cùng commit và snapshot.

## 9. Quy ước lưu bằng chứng

Thư mục đề xuất:

`evaluation/reports/scrum51/`

Cấu trúc:

- environment/
- mock/
- real/
- defects/
- retest/
- expert-review/

Tên bằng chứng đề xuất:

- AT-01-MOCK-create-matter.png
- AT-04A-MOCK-Q01-response.json
- AT-04B-REAL-Q02-response.json
- AT-05B-REAL-Q03-citations.png
- AT-07A-REAL-clarification.png
- AT-08-REAL-history.png
- AT-09-REAL-Q01-report.docx
- AT-10-REAL-e2e-result.md

Các tên trên là quy ước dự kiến, chưa phải file bằng chứng đã được tạo.

Mỗi bằng chứng cần liên kết với:

- Test ID.
- Chế độ AI.
- Commit ứng dụng.
- Snapshot.
- Thời điểm kiểm thử.
- Mã hồ sơ hoặc mã lịch sử nếu có.
- Kết quả thực tế.

## 10. Quản lý lỗi và kiểm tra lại

### 10.1. Mức độ ảnh hưởng

| Mức độ | Mô tả |
|---|---|
| Critical | Rò rỉ dữ liệu, mất dữ liệu hoặc lỗi nghiêm trọng khiến hệ thống không thể sử dụng |
| High | Chức năng chính không hoạt động hoặc trả lời pháp luật sai nghiêm trọng |
| Medium | Chức năng hoạt động không đầy đủ hoặc có sai lệch cần sửa |
| Low | Lỗi hiển thị, nội dung giao diện hoặc trải nghiệm ít ảnh hưởng |

### 10.2. Mẫu ghi nhận lỗi

| Trường | Nội dung cần ghi |
|---|---|
| Defect ID | SCRUM51-BUG-XXX |
| Test ID | Ca phát hiện lỗi |
| AI Mode | Mock hoặc Real |
| Commit | Phiên bản phát hiện lỗi |
| Snapshot | Phiên bản dữ liệu |
| Steps | Các bước tái hiện |
| Expected | Kết quả mong đợi |
| Actual | Kết quả thực tế |
| Severity | Mức độ ảnh hưởng |
| Evidence | Bằng chứng |
| Assignee | Người xử lý được thống nhất |
| Status | Open/In Progress/Fixed/Closed |
| Retest | Kết quả kiểm tra lại |

### 10.3. Hướng phân loại người xử lý

- Backend, phân quyền, lưu lịch sử: Luân.
- Giao diện và thao tác frontend: Phước.
- Triển khai, môi trường và cấu hình demo: KP.
- Dữ liệu pháp luật, metadata và ánh xạ nguồn: Duyên.
- Truy hồi nguồn: Thanh.
- Guardrails và xử lý AI: An hoặc thành viên phụ trách tương ứng.
- Điều phối nghiệm thu và rà soát yêu cầu: Quân.
- Ghi nhận lỗi và retest: Mai Hoàng Đan.

Đây là hướng phân loại dự kiến, không phải danh sách lỗi đã được giao.

### 10.4. Tình trạng lỗi hiện tại

Chưa thực hiện nghiệm thu trên bản demo chung nên chưa có lỗi phần mềm được xác nhận trong phạm vi SCRUM-51.

Không tạo lỗi giả từ các điều kiện đang chờ bàn giao.

## 11. Danh sách blocker và điều kiện cần xác nhận

| ID | Nội dung | Ảnh hưởng | Phối hợp | Trạng thái |
|---|---|---|---|---|
| BL-01 | Chưa bàn giao địa chỉ bản demo chung và commit chính thức | Toàn bộ 10 ca | Luân/Phúc | OPEN |
| BL-02 | Chưa xác nhận SHA256 và dữ liệu snapshot đã nạp vào database demo | Các ca phụ thuộc dữ liệu | Duyên/Luân | OPEN |
| BL-03 | Chưa xác nhận cấu hình Mock AI và Real AI | Kiểm thử hai chế độ | KP/Luân | OPEN |
| BL-04 | Chưa xác nhận đầy đủ nguồn và đáp án Q01, Q02, Q03 | AT-04/05/06 và các ca phụ thuộc | Duyên/người có chuyên môn | OPEN |
| BL-05 | Chưa xác nhận hai tài khoản thuộc hai tổ chức để kiểm tra phân quyền | AT-03 | Luân | OPEN |

### 11.1. Rủi ro cần kiểm tra khi nhận demo

- Frontend có thể chưa hỗ trợ chỉnh sửa hồ sơ.
- Frontend có thể chỉ hỗ trợ chọn kỳ thuế theo năm.
- Frontend có thể chưa hỗ trợ chuyển đổi tài khoản trực tiếp.
- Một số thông tư cũ có expiry_date = null.
- Một số nội dung OCR và citation_path cần đối chiếu với Điều, Khoản, Điểm thực tế.
- Cần kiểm tra snapshot có đủ văn bản hướng dẫn cần thiết để trả lời Q02 hay không.
- Cần kiểm tra hệ thống phân biệt ngày hiệu lực chung và điều khoản chuyển tiếp của Q03.

Các nội dung trên là rủi ro hoặc giới hạn cần xác minh, chưa được kết luận là lỗi của bản demo chung.

### 11.2. Môi trường cá nhân

Docker/WSL trên máy kiểm thử cá nhân chưa hoạt động đầy đủ.

Ưu tiên sử dụng bản demo chung được bàn giao. Không xem môi trường cá nhân là blocker của toàn nhóm nếu bản demo chung có thể truy cập và kiểm thử.

## 12. Điều kiện hoàn thành SCRUM-51

- Bộ 10 ca được cập nhật theo yêu cầu Quân.
- Xác nhận cùng commit ứng dụng và snapshot.
- Thực hiện đầy đủ các ca Mock AI và Real AI.
- Ghi rõ kết quả thực tế, trạng thái và bằng chứng.
- Hoàn tất đối chiếu nguồn và đáp án chuyên môn.
- Ghi nhận lỗi phát sinh và người xử lý.
- Retest các lỗi đã sửa.
- Tổng hợp các ca PASS, FAIL, BLOCKED và PENDING REVIEW.
- Bàn giao kết quả để Quân cùng xác nhận nghiệm thu.

## 13. Kết luận tại thời điểm chuẩn bị

Đã cập nhật bộ 10 ca nghiệm thu theo yêu cầu của Quân và ánh xạ dữ liệu dự kiến từ snapshot v2.0-scrum49.

Đã xác định commit ứng dụng ứng viên 7410335 thông qua lịch sử Git.

Ba câu hỏi Q01, Q02 và Q03 đã được đưa vào kế hoạch. Căn cứ và đáp án pháp luật vẫn ở trạng thái chờ rà soát chuyên môn.

Chưa thực hiện nghiệm thu trên bản demo chung. Không xác nhận PASS cho bất kỳ ca nào tại thời điểm này.

Bước tiếp theo là bàn giao bảng cập nhật và danh sách blocker cho Quân, sau đó phối hợp chạy nghiệm thu khi Luân/Phúc bàn giao môi trường chung.