# SCRUM-50 — Truy hồi offline trên snapshot v2.0-scrum49

- Thời điểm chạy: `2026-12-13T15:47:38+07:00` đến `2026-12-13T15:48:36+07:00` (Asia/Bangkok)
- Commit mã trong workspace: `6c90417cc20ee863c3842d5be5bb212735baa6b1`
- Commit dữ liệu: `884b5940988dccff0ce168a933e0aef6fa5ab583`
- Nguồn câu nghiệm thu: `evaluation/reports/scrum50/inputs/SCRUM-51-TEST-PLAN.md` tại commit `1a6e5b33c522ba4a3586f48eda52e1f788c42783`
- Snapshot: `v2.0-scrum49` — 1,676 đoạn, SHA-256 `a35a51df94d7c01681246bf1ff66e44cada95648e40e55ef5945b09df3355ba9` (LF chuẩn hóa)
- Tệp snapshot người dùng gửi, SHA-256 nguyên trạng: `1bd3300fb078a18c8fad7a16d408454d30f70eaa1ec587f639089223b5161a5d`
- Phạm vi: JSON snapshot cục bộ; không truy cập DB chung, không tính thời gian mạng/API.

## Kết quả

- Pilot: 30/30 nhóm căn cứ trong top 10; macro Recall@10 `100.0%` trên 24 câu.
- 3 câu nghiệm thu Q01–Q03 (nguyên văn từ kế hoạch SCRUM-51): 8/8 nhóm căn cứ trong top 10.
- Kiểm tra lọc AT-05: 3/3 điều kiện lọc đạt.
- Vấn đề ghi nhận: thiếu nguồn 2; bị lọc ngoài dự kiến 0; lỗi xếp hạng 0.
- Thời gian mỗi truy vấn (lọc ứng viên + dựng chỉ mục + xếp hạng, 10 lần/câu): median `145.025 ms`, p95 `355.637 ms`; thời gian nạp snapshot `19.611 ms`.

## Theo câu

| Ca | Nhóm | Ứng viên | Căn cứ top 10 | Recall@10 | Median ms | P95 ms |
|---|---|---:|---:|---:|---:|---:|
| SCRUM50-ACC-01 | acceptance | 912 | 1/1 | 100.0% | 191.568 | 323.928 |
| SCRUM50-ACC-02 | acceptance | 912 | 5/5 | 100.0% | 321.282 | 378.049 |
| SCRUM50-ACC-03 | acceptance | 373 | 2/2 | 100.0% | 117.993 | 144.451 |
| SCRUM50-AT05-BEFORE-2026-07 | filter_check | 217 | 0/0 | n/a | 93.605 | 125.314 |
| SCRUM50-AT05-ON-2026-07-01 | filter_check | 373 | 0/0 | n/a | 119.330 | 158.540 |
| VN-TAX-001 | pilot | 912 | 1/1 | 100.0% | 315.836 | 401.025 |
| VN-TAX-002 | pilot | 912 | 1/1 | 100.0% | 297.125 | 370.698 |
| VN-TAX-003 | pilot | 912 | 1/1 | 100.0% | 319.698 | 345.989 |
| VN-TAX-004 | pilot | 912 | 2/2 | 100.0% | 294.491 | 338.376 |
| VN-TAX-005 | pilot | 912 | 1/1 | 100.0% | 278.159 | 769.718 |
| VN-TAX-006 | pilot | 912 | 2/2 | 100.0% | 204.045 | 271.831 |
| VN-TAX-007 | pilot | 912 | 1/1 | 100.0% | 239.827 | 497.912 |
| VN-TAX-008 | pilot | 912 | 1/1 | 100.0% | 303.545 | 387.279 |
| VN-TAX-009 | pilot | 391 | 1/1 | 100.0% | 137.768 | 148.769 |
| VN-TAX-010 | pilot | 391 | 2/2 | 100.0% | 148.760 | 186.251 |
| VN-TAX-011 | pilot | 391 | 1/1 | 100.0% | 174.242 | 687.294 |
| VN-TAX-012 | pilot | 391 | 1/1 | 100.0% | 189.997 | 228.716 |
| VN-TAX-013 | pilot | 391 | 1/1 | 100.0% | 142.777 | 193.802 |
| VN-TAX-014 | pilot | 391 | 2/2 | 100.0% | 132.541 | 156.016 |
| VN-TAX-015 | pilot | 391 | 1/1 | 100.0% | 149.379 | 179.152 |
| VN-TAX-016 | pilot | 373 | 1/1 | 100.0% | 128.189 | 202.270 |
| VN-TAX-017 | pilot | 373 | 1/1 | 100.0% | 116.001 | 171.505 |
| VN-TAX-018 | pilot | 373 | 2/2 | 100.0% | 118.761 | 170.036 |
| VN-TAX-019 | pilot | 373 | 1/1 | 100.0% | 101.998 | 126.888 |
| VN-TAX-020 | pilot | 373 | 1/1 | 100.0% | 119.006 | 275.165 |
| VN-TAX-021 | pilot | 373 | 1/1 | 100.0% | 110.311 | 134.768 |
| VN-TAX-022 | pilot | 373 | 1/1 | 100.0% | 96.035 | 199.625 |
| VN-TAX-023 | pilot | 373 | 2/2 | 100.0% | 106.032 | 130.154 |
| VN-TAX-024 | pilot | 373 | 1/1 | 100.0% | 118.858 | 145.599 |

## Đối chiếu ID và giới hạn

Bảng pilot cũ có 55 ID. 31 ID khớp cả nội dung; 24 ID ghép duy nhất theo văn bản/Điều/Khoản/Điểm/trang nhưng nội dung đã khác. Hai câu chỉ hỏi số hiệu văn bản dùng toàn bộ stable_id của văn bản, theo quy tắc trong README pilot.

Ba câu nghiệm thu được dùng nguyên văn từ kế hoạch SCRUM-51; 8 stable ID cần có cũng được đối chiếu với tài liệu đó và snapshot. Các kịch bản AT-05 kiểm tra bộ lọc ngày.
Q02 được truy hồi kèm dữ kiện tình huống đã cung cấp (phương pháp khấu trừ, nguyên liệu trong nước dùng cho hoạt động chịu thuế, chưa xác nhận hóa đơn và thanh toán); các căn cứ pháp lý kỳ vọng không được đưa vào câu truy vấn.

Tình huống khấu trừ VAT còn thiếu dữ kiện về hóa đơn, thanh toán, mục đích sử dụng và nguồn hướng dẫn mới. Kết quả truy hồi không đủ để kết luận doanh nghiệp giả lập được khấu trừ; báo cáo chỉ đo khả năng tìm nguồn.

## Nhóm căn cứ chưa vào top 10

| Ca | Evidence | Phân loại | Thứ hạng tốt nhất | Stable ID cần kiểm tra |
|---|---|---|---:|---|

## Nguồn còn thiếu đã biết

- **ACC-02-MISSING-DECREE — Nghị định hướng dẫn:** Tài liệu đối chiếu ghi thiếu Nghị định quy định chi tiết Luật 48/2024/QH15 có hiệu lực từ 01/07/2025, cần cho các ngoại lệ về điều kiện thanh toán.
- **ACC-02-MISSING-CIRCULAR — Thông tư hướng dẫn mới:** Tài liệu đối chiếu ghi thiếu Thông tư hướng dẫn mới có hiệu lực từ 01/07/2025 cho các trường hợp thanh toán đặc thù.

Các câu pilot đang ở trạng thái DRAFT. Kết quả này không phải nghiệm thu chính thức trên DB chung.
