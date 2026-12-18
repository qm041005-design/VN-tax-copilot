# Báo cáo độ phủ dữ liệu pháp luật — v2.1-scrum58

## 1. Tổng quan snapshot
- Phiên bản snapshot: `v2.1-scrum58`
- Tổng số file OCR đầu vào: **10**
- Văn bản nạp thành công: **10/10**
- Văn bản bị từ chối (không ép tạo đoạn khi thiếu đầu vào): **0**
- Tổng số trang PDF/OCR nguồn: **571**
- Tổng số đoạn pháp lý (`chunks`): **1676**
- Tổng số cảnh báo đoạn (`segment_issues`): **0**
- Quan hệ văn bản được ghi nhận: **13**
- Ghi nhận kỳ áp dụng hoặc chuyển tiếp: **3**

## 2. Độ phủ văn bản / trang / điều khoản
| File nguồn | Số hiệu (`doc_code`) | Loại | Sắc thuế | Trang có đoạn / Tổng trang OCR | Số đoạn | Số Điều | Ngày hiệu lực | Ngày hết hiệu lực toàn văn |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| LUAT109_2025.json | `109/2025/QH15` | LUAT | TNCN | 15/15 | 156 | 29 | 2026-07-01 | Chưa xác minh |
| LUAT48_2024.json | `48/2024/QH15` | LUAT | VAT | 19/20 | 151 | 18 | 2025-07-01 | Chưa xác minh |
| LUAT67_2025.json | `67/2025/QH15` | LUAT | TNDN | 21/21 | 171 | 20 | 2025-10-01 | Chưa xác minh |
| ND123_2020.json | `123/2020/NĐ-CP` | NGHI_DINH | VAT | 67/123 | 392 | 61 | 2022-07-01 | Chưa xác minh |
| ND70_2025.json | `70/2025/NĐ-CP` | NGHI_DINH | VAT | 41/74 | 82 | 4 | 2025-06-01 | Chưa xác minh |
| TT111_2013.json | `111/2013/TT-BTC` | THONG_TU | TNCN | 62/78 | 217 | 30 | 2013-10-01 | 2026-07-01 |
| TT219_2013.json | `219/2013/TT-BTC` | THONG_TU | VAT | 66/83 | 226 | 22 | 2014-01-01 | 2025-07-01 |
| TT26_2015.json | `26/2015/TT-BTC` | THONG_TU | VAT | 27/43 | 61 | 5 | 2015-01-01 | Chưa xác minh |
| TT78_2014.json | `78/2014/TT-BTC` | THONG_TU | TNDN | 56/76 | 180 | 24 | 2014-08-02 | 2026-03-12 |
| TT96_2015.json | `96/2015/TT-BTC` | THONG_TU | TNDN | 17/38 | 40 | 15 | 2015-08-06 | 2026-03-12 |

## 3. Phần còn thiếu, giới hạn OCR và cảnh báo
- **Văn bản lỗi (`failed_documents`):** 0. Đã tách đoạn cho 10 văn bản.
- **Cảnh báo `segment_issues`:** 0 (0 trùng `stable_id`, 0 nhảy số Điều, 0 OCR chưa xác nhận).
- **Kiểm tra rác OCR (BOM / số trang lạc):** 0 lỗi phát hiện.

## 4. Siêu dữ liệu chưa xác định / cần rà soát trước bản AI chính thức
| Số hiệu (`doc_code`) | Trường chưa xác định / trạng thái chờ |
| :--- | :--- |
| `109/2025/QH15` | `expiry_date` (null); `expert_review_status=PENDING` |
| `48/2024/QH15` | `expiry_date` (null); `expert_review_status=PENDING` |
| `67/2025/QH15` | `expiry_date` (null); `expert_review_status=PENDING` |
| `123/2020/NĐ-CP` | `expiry_date` (null); `expert_review_status=PENDING` |
| `70/2025/NĐ-CP` | `expiry_date` (null); `expert_review_status=PENDING` |
| `111/2013/TT-BTC` | `expert_review_status=PENDING` |
| `219/2013/TT-BTC` | `expert_review_status=PENDING` |
| `26/2015/TT-BTC` | `expiry_date` (null); `expert_review_status=PENDING` |
| `78/2014/TT-BTC` | `expert_review_status=PENDING` |
| `96/2015/TT-BTC` | `expert_review_status=PENDING` |

- Giá trị `expiry_date = null` biểu thị chưa có mốc hết hiệu lực toàn văn được ghi nhận. Quan hệ theo điều khoản và ngoại lệ theo kỳ nằm trong `legal_metadata` khi có dữ liệu đối chiếu.
- Quyền sử dụng dữ liệu và phạm vi áp dụng sản xuất (`rights and applicability review`) vẫn ở trạng thái chờ duyệt (`pending_rights_and_applicability_review`).
