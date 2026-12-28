# Báo cáo độ phủ dữ liệu pháp luật — v2.0-scrum49

## 1. Tổng quan snapshot
- Phiên bản snapshot: `v2.0-scrum49`
- Tổng số file OCR đầu vào: **10**
- Văn bản nạp thành công: **10/10**
- Văn bản bị từ chối (không ép tạo đoạn khi thiếu đầu vào): **0**
- Tổng số trang PDF/OCR nguồn: **571**
- Tổng số đoạn pháp lý (`chunks`): **1676**
- Tổng số cảnh báo đoạn (`segment_issues`): **0**

## 2. Độ phủ văn bản / trang / điều khoản
| File nguồn | Số hiệu (`doc_code`) | Loại | Sắc thuế | Trang có đoạn / Tổng trang OCR | Số đoạn | Số Điều | Ngày hiệu lực |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| LUAT109_2025.json | `109/2025/QH15` | LUAT | TNCN | 15/15 | 156 | 29 | 2026-07-01 |
| LUAT48_2024.json | `48/2024/QH15` | LUAT | VAT | 19/20 | 151 | 18 | 2025-07-01 |
| LUAT67_2025.json | `67/2025/QH15` | LUAT | TNDN | 21/21 | 171 | 20 | 2025-10-01 |
| ND123_2020.json | `123/2020/NĐ-CP` | NGHI_DINH | VAT | 67/123 | 392 | 61 | 2022-07-01 |
| ND70_2025.json | `70/2025/NĐ-CP` | NGHI_DINH | VAT | 41/74 | 82 | 4 | 2025-06-01 |
| TT111_2013.json | `111/2013/TT-BTC` | THONG_TU | TNCN | 62/78 | 217 | 30 | 2013-10-01 |
| TT219_2013.json | `219/2013/TT-BTC` | THONG_TU | VAT | 66/83 | 226 | 22 | 2014-01-01 |
| TT26_2015.json | `26/2015/TT-BTC` | THONG_TU | VAT | 27/43 | 61 | 5 | 2015-01-01 |
| TT78_2014.json | `78/2014/TT-BTC` | THONG_TU | TNDN | 56/76 | 180 | 24 | 2014-08-02 |
| TT96_2015.json | `96/2015/TT-BTC` | THONG_TU | TNDN | 17/38 | 40 | 15 | 2015-08-06 |

## 3. Phần còn thiếu, giới hạn OCR và cảnh báo
- **Văn bản lỗi (`failed_documents`):** 0 — toàn bộ 10/10 văn bản (bao gồm `26/2015/TT-BTC`) đã đủ trang đầu vào để tách Điều hợp lệ.
- **Cảnh báo `segment_issues`:** 0 (0 trùng `stable_id`, 0 nhảy số Điều, 0 OCR chưa xác nhận).
- **Kiểm tra rác OCR (BOM / số trang lạc):** 0 lỗi phát hiện.
- **Giới hạn phạm vi rà soát trang OCR (theo `package_acceptance_v1.2-scrum39.json`):**
  - Đã rà soát thủ công: **44** trang mẫu đại diện + **2** trang độ tin cậy thấp (`ND123_2020` trang 120, `ND70_2025` trang 56).
  - Chưa rà soát thủ công từng trang: **525** trang còn lại.
  - Các trang phụ lục/biểu mẫu không có đầu mục `Điều` vẫn có trong gói OCR nhưng không tạo thành đoạn điều luật (nên cột *Trang có đoạn* nhỏ hơn *Tổng trang OCR*).
  - Bảng Mẫu `01/BK-ĐCTT` tại `ND70_2025` trang 56 đã xác nhận cấu trúc 28 cột, chưa chép tay giá trị ô ví dụ.

## 4. Siêu dữ liệu chưa xác định / cần rà soát trước bản AI chính thức
| Số hiệu (`doc_code`) | Trường chưa xác định / trạng thái chờ |
| :--- | :--- |
| `109/2025/QH15` | `expiry_date` (null); `amends_doc_code` (null); `replaces_doc_code` (null); `expert_review_status=PENDING` |
| `48/2024/QH15` | `expiry_date` (null); `amends_doc_code` (null); `replaces_doc_code` (null); `expert_review_status=PENDING` |
| `67/2025/QH15` | `expiry_date` (null); `amends_doc_code` (null); `replaces_doc_code` (null); `expert_review_status=PENDING` |
| `123/2020/NĐ-CP` | `expiry_date` (null); `amends_doc_code` (null); `replaces_doc_code` (null); `expert_review_status=PENDING` |
| `70/2025/NĐ-CP` | `expiry_date` (null); `amends_doc_code` (null); `replaces_doc_code` (null); `expert_review_status=PENDING` |
| `111/2013/TT-BTC` | `expiry_date` (null); `amends_doc_code` (null); `replaces_doc_code` (null); `expert_review_status=PENDING` |
| `219/2013/TT-BTC` | `expiry_date` (null); `amends_doc_code` (null); `replaces_doc_code` (null); `expert_review_status=PENDING` |
| `26/2015/TT-BTC` | `expiry_date` (null); `amends_doc_code` (null); `replaces_doc_code` (null); `expert_review_status=PENDING` |
| `78/2014/TT-BTC` | `expiry_date` (null); `amends_doc_code` (null); `replaces_doc_code` (null); `expert_review_status=PENDING` |
| `96/2015/TT-BTC` | `expiry_date` (null); `amends_doc_code` (null); `replaces_doc_code` (null); `expert_review_status=PENDING` |

- **Lưu ý quan trọng:** Các Thông tư cũ (`219/2013/TT-BTC`, `26/2015/TT-BTC`, `78/2014/TT-BTC`, `96/2015/TT-BTC`, `111/2013/TT-BTC`) hiện vẫn để `expiry_date = null` theo thỏa thuận bản pilot, cần điền ngày hết hiệu lực và quan hệ `amends_doc_code`/`replaces_doc_code` trước đợt demo có AI.
- Quyền sử dụng dữ liệu và phạm vi áp dụng sản xuất (`rights and applicability review`) vẫn ở trạng thái chờ duyệt (`pending_rights_and_applicability_review`).
## Bổ sung đối chiếu nạp backend & lưu ý khi demo (v2.0-scrum49)
- **Kết quả nạp backend importer:** Đã kiểm tra nạp trên `snapshot_v2.0-scrum49.json` (commit `7ebe615`, ngày `2026-12-09 22:43 +0700`, xem bằng chứng `log_nap_v2.0.txt`).
- **Trường `expiry_date`:** Hiện để `null` (**chưa xác định**) trên cả 10 văn bản, bao gồm các Thông tư cũ (`111/2013/TT-BTC`, `219/2013/TT-BTC`, `26/2015/TT-BTC`, `78/2014/TT-BTC`, `96/2015/TT-BTC`).
- **Các đoạn có lỗi OCR/công thức chưa đối chiếu (ngoài 8 đoạn chính của 10 ca test, cần lưu ý nếu bị hỏi khi demo):**
  - `67/2025/QH15` — Điều 13 (lỗi dấu OCR: `"Ap dung thué suat 10%"`) — **chưa đối chiếu/chưa sửa OCR**.
  - `67/2025/QH15` — Điều 7 (phần công thức) — **chưa đối chiếu/chưa sửa OCR**.
  - `219/2013/TT-BTC` — Điều 12 (phần công thức khấu trừ) — **chưa đối chiếu/chưa sửa OCR**.
