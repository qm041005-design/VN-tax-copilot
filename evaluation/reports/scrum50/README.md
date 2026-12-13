# SCRUM-50 — Truy hồi offline trên snapshot v2.0-scrum49

- Thời điểm chạy: `2026-12-13T14:49:04+07:00` đến `2026-12-13T14:49:55+07:00` (Asia/Bangkok)
- Commit mã trong workspace: `a54cd773ec5dff83fb618f77728870d25418d70d`
- Commit dữ liệu: `884b5940988dccff0ce168a933e0aef6fa5ab583`
- Nguồn câu nghiệm thu: `docs/integration/SCRUM-51-TEST-PLAN.md` tại commit `1a6e5b33c522ba4a3586f48eda52e1f788c42783`
- Snapshot: `v2.0-scrum49` — 1,676 đoạn, SHA-256 `a35a51df94d7c01681246bf1ff66e44cada95648e40e55ef5945b09df3355ba9` (LF chuẩn hóa)
- Tệp snapshot người dùng gửi, SHA-256 nguyên trạng: `1bd3300fb078a18c8fad7a16d408454d30f70eaa1ec587f639089223b5161a5d`
- Phạm vi: JSON snapshot cục bộ; không truy cập DB chung, không tính thời gian mạng/API.

## Kết quả

- Pilot: 29/30 nhóm căn cứ trong top 10; macro Recall@10 `97.9%` trên 24 câu.
- 3 câu nghiệm thu Q01–Q03 (nguyên văn từ kế hoạch SCRUM-51): 3/8 nhóm căn cứ trong top 10.
- Kiểm tra lọc AT-05: 3/3 điều kiện lọc đạt.
- Vấn đề ghi nhận: thiếu nguồn 2; bị lọc ngoài dự kiến 0; lỗi xếp hạng 7.
- Thời gian mỗi truy vấn (lọc ứng viên + dựng chỉ mục + xếp hạng, 10 lần/câu): median `115.071 ms`, p95 `336.360 ms`; thời gian nạp snapshot `23.796 ms`.

## Theo câu

| Ca | Nhóm | Ứng viên | Căn cứ top 10 | Recall@10 | Median ms | P95 ms |
|---|---|---:|---:|---:|---:|---:|
| SCRUM50-ACC-01 | acceptance | 912 | 1/1 | 100.0% | 252.343 | 351.865 |
| SCRUM50-ACC-02 | acceptance | 912 | 0/5 | 0.0% | 297.357 | 328.909 |
| SCRUM50-ACC-03 | acceptance | 373 | 2/2 | 100.0% | 101.036 | 131.100 |
| SCRUM50-AT05-BEFORE-2026-07 | filter_check | 217 | 0/1 | 0.0% | 85.011 | 114.488 |
| SCRUM50-AT05-ON-2026-07-01 | filter_check | 373 | 1/1 | 100.0% | 102.907 | 115.030 |
| VN-TAX-001 | pilot | 912 | 1/1 | 100.0% | 313.388 | 354.680 |
| VN-TAX-002 | pilot | 912 | 1/1 | 100.0% | 268.243 | 326.700 |
| VN-TAX-003 | pilot | 912 | 1/1 | 100.0% | 283.368 | 411.766 |
| VN-TAX-004 | pilot | 912 | 1/2 | 50.0% | 269.061 | 337.120 |
| VN-TAX-005 | pilot | 912 | 1/1 | 100.0% | 254.594 | 365.916 |
| VN-TAX-006 | pilot | 912 | 2/2 | 100.0% | 301.018 | 390.642 |
| VN-TAX-007 | pilot | 912 | 1/1 | 100.0% | 276.781 | 309.128 |
| VN-TAX-008 | pilot | 912 | 1/1 | 100.0% | 264.412 | 508.092 |
| VN-TAX-009 | pilot | 391 | 1/1 | 100.0% | 131.948 | 201.202 |
| VN-TAX-010 | pilot | 391 | 2/2 | 100.0% | 144.899 | 182.876 |
| VN-TAX-011 | pilot | 391 | 1/1 | 100.0% | 111.704 | 154.977 |
| VN-TAX-012 | pilot | 391 | 1/1 | 100.0% | 104.150 | 146.333 |
| VN-TAX-013 | pilot | 391 | 1/1 | 100.0% | 121.382 | 148.524 |
| VN-TAX-014 | pilot | 391 | 2/2 | 100.0% | 111.412 | 151.667 |
| VN-TAX-015 | pilot | 391 | 1/1 | 100.0% | 108.781 | 145.686 |
| VN-TAX-016 | pilot | 373 | 1/1 | 100.0% | 84.490 | 112.964 |
| VN-TAX-017 | pilot | 373 | 1/1 | 100.0% | 81.223 | 104.755 |
| VN-TAX-018 | pilot | 373 | 2/2 | 100.0% | 72.221 | 117.294 |
| VN-TAX-019 | pilot | 373 | 1/1 | 100.0% | 77.162 | 91.398 |
| VN-TAX-020 | pilot | 373 | 1/1 | 100.0% | 101.858 | 124.379 |
| VN-TAX-021 | pilot | 373 | 1/1 | 100.0% | 73.779 | 96.003 |
| VN-TAX-022 | pilot | 373 | 1/1 | 100.0% | 74.068 | 85.036 |
| VN-TAX-023 | pilot | 373 | 2/2 | 100.0% | 78.618 | 110.436 |
| VN-TAX-024 | pilot | 373 | 1/1 | 100.0% | 78.723 | 167.158 |

## Đối chiếu ID và giới hạn

Bảng pilot cũ có 55 ID. 31 ID khớp cả nội dung; 24 ID ghép duy nhất theo văn bản/Điều/Khoản/Điểm/trang nhưng nội dung đã khác. Hai câu chỉ hỏi số hiệu văn bản dùng toàn bộ stable_id của văn bản, theo quy tắc trong README pilot.

Ba câu nghiệm thu được dùng nguyên văn từ kế hoạch SCRUM-51; 8 stable ID cần có cũng được đối chiếu với tài liệu đó và snapshot. Các kịch bản AT-05 kiểm tra bộ lọc ngày.

Tình huống khấu trừ VAT còn thiếu dữ kiện về hóa đơn, thanh toán, mục đích sử dụng và nguồn hướng dẫn mới. Kết quả truy hồi không đủ để kết luận doanh nghiệp giả lập được khấu trừ; báo cáo chỉ đo khả năng tìm nguồn.

## Nhóm căn cứ chưa vào top 10

| Ca | Evidence | Phân loại | Thứ hạng tốt nhất | Stable ID cần kiểm tra |
|---|---|---|---:|---|
| SCRUM50-ACC-02 | A2-K1-Pa | ranking_error / acceptable_source_ranked_below_top10 | 46 | 48/2024/QH15::D14::K1::Pa |
| SCRUM50-ACC-02 | A2-K2-Pa | ranking_error / acceptable_source_ranked_below_top10 | 61 | 48/2024/QH15::D14::K2::Pa |
| SCRUM50-ACC-02 | A2-K2-Pb | ranking_error / acceptable_source_ranked_below_top10 | 48 | 48/2024/QH15::D14::K2::Pb |
| SCRUM50-ACC-02 | A2-K3-P0 | ranking_error / acceptable_source_ranked_below_top10 | 85 | 48/2024/QH15::D14::K3::P0 |
| SCRUM50-ACC-02 | A2-K4-P0 | ranking_error / acceptable_source_ranked_below_top10 | 851 | 48/2024/QH15::D14::K4::P0 |
| SCRUM50-AT05-BEFORE-2026-07 | AT05-2025-111 | ranking_error / acceptable_source_ranked_below_top10 | 32 | 111/2013/TT-BTC::D9::K2::Pa |
| VN-TAX-004 | E1 | ranking_error / acceptable_source_ranked_below_top10 | 47 | 48/2024/QH15::D4::K2::P0 |

## Nguồn còn thiếu đã biết

- **ACC-02-MISSING-DECREE — Nghị định hướng dẫn:** Tài liệu đối chiếu ghi thiếu Nghị định quy định chi tiết Luật 48/2024/QH15 có hiệu lực từ 01/07/2025, cần cho các ngoại lệ về điều kiện thanh toán.
- **ACC-02-MISSING-CIRCULAR — Thông tư hướng dẫn mới:** Tài liệu đối chiếu ghi thiếu Thông tư hướng dẫn mới có hiệu lực từ 01/07/2025 cho các trường hợp thanh toán đặc thù.

Các câu pilot đang ở trạng thái DRAFT. Kết quả này không phải nghiệm thu chính thức trên DB chung.
