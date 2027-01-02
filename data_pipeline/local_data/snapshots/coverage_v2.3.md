# Báo cáo độ phủ dữ liệu pháp luật — v2.3

## 1. Tổng quan snapshot
- Phiên bản snapshot: `v2.3`
- Dữ liệu đầu vào: **16** tệp (13 OCR JSON và 2 TXT Công báo, 1 bản chép PDF ký)
- Văn bản có trong snapshot: **16/16**
- Văn bản bị từ chối (không ép tạo đoạn khi thiếu đầu vào): **0**
- Tổng số trang PDF/OCR nguồn: **796**
- Tổng số đoạn pháp lý (`chunks`): **2219**
- Tổng số cảnh báo đoạn (`segment_issues`): **0**
- Quan hệ văn bản được ghi nhận: **18**
- Ghi nhận kỳ áp dụng hoặc chuyển tiếp: **3**
- Ngoại lệ ngày hiệu lực theo điều khoản: **2**

## 2. Độ phủ văn bản / trang / điều khoản
| File nguồn | Số hiệu (`doc_code`) | Loại | Sắc thuế | Trang bắt đầu đoạn đã ghi / Tổng trang PDF | Số đoạn | Số Điều | Ngày hiệu lực | Ngày hết hiệu lực toàn văn |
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
| 181-2025-ND-CP.txt | `181/2025/NĐ-CP` | NGHI_DINH | VAT | 49/75 | 283 | 40 | 2025-07-01 | Chưa xác minh |
| 69-2025-TT-BTC.txt | `69/2025/TT-BTC` | THONG_TU | VAT | 13/21 | 69 | 10 | 2025-07-01 | Chưa xác minh |
| LUAT90_2025.pages.json | `90/2025/QH15` | LUAT | VAT | 60/60 | 67 | 10 | 2025-07-01 | Chưa xác minh |
| supplemental_sources/scrum75/scrum75_ocr_v1/LUAT108_2025/LUAT108_2025.json | `108/2025/QH15` | LUAT | VAT, PIT, CIT | 65/65 | 117 | 53 | 2026-07-01 | Chưa xác minh |
| supplemental_sources/scrum75/scrum75_ocr_v1/LUAT149_2025/LUAT149_2025.json | `149/2025/QH15` | LUAT | VAT | 2/2 | 2 | 2 | 2026-01-01 | Chưa xác minh |
| supplemental_sources/scrum75/law09_signed_transcription.json | `09/2026/QH16` | LUAT | PIT, VAT, CIT | 2/2 | 5 | 5 | 2026-04-24 | Chưa xác minh |

## 3. Phần còn thiếu, giới hạn OCR và cảnh báo
- **Văn bản lỗi (`failed_documents`):** 0. Đã tách đoạn cho 16 văn bản.
- **Cảnh báo cấu trúc đoạn (`segment_issues`):** 0.
- Hàng đợi SCRUM-66 còn **109** tín hiệu đối chiếu OCR. Tín hiệu OCR tách riêng với lỗi cấu trúc và số trang đã gắn.
- Hàng đợi SCRUM-75 có **335** đoạn, còn **0** đoạn chưa có trang bắt đầu. Xem phương pháp theo từng mã đoạn ở `page_mapping_v2.3.csv`.
- SCRUM-75 còn **6** trang có cờ OCR ở Luật 108, Luật 149 và văn bản hợp nhất 112.
- `181/2025/NĐ-CP`: đã xác minh trang bắt đầu cho **3** đoạn. Còn **0** đoạn chưa có số trang PDF. Đối chiếu tự động bản OCR theo trang: **280** đoạn.
- `69/2025/TT-BTC`: đã xác minh trang bắt đầu cho **2** đoạn. Còn **0** đoạn chưa có số trang PDF. Đối chiếu tự động bản OCR theo trang: **67** đoạn.
- `90/2025/QH15`: đã xác minh trang bắt đầu cho **1** đoạn. Còn **0** đoạn chưa có số trang PDF. Đối chiếu tự động bản OCR theo trang: **66** đoạn.
- `108/2025/QH15`: đã xác minh trang bắt đầu cho **0** đoạn. Còn **0** đoạn chưa có số trang PDF. Đối chiếu tự động bản OCR theo trang: **117** đoạn.
- `149/2025/QH15`: đã xác minh trang bắt đầu cho **0** đoạn. Còn **0** đoạn chưa có số trang PDF. Đối chiếu tự động bản OCR theo trang: **2** đoạn.
- `09/2026/QH16`: đã xác minh trang bắt đầu cho **5** đoạn. Còn **0** đoạn chưa có số trang PDF. Đối chiếu tự động bản OCR theo trang: **0** đoạn.
- **Kiểm tra rác OCR (BOM / số trang lạc):** 5 lỗi phát hiện. Mẫu: ["90/2025/QH15::D2::K0::P0::O7: stray_num='2'", "90/2025/QH15::D7::K0::P0::O4: stray_num='4'", "90/2025/QH15::D7::K0::P0::O14: stray_num='33'", "108/2025/QH15::D13::K0::P0::O1: stray_num='1'", "108/2025/QH15::D39::K0::P0::O5: stray_num='30'"]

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
| `181/2025/NĐ-CP` | `expiry_date` (null); `expert_review_status=PENDING` |
| `69/2025/TT-BTC` | `expiry_date` (null); `expert_review_status=PENDING` |
| `90/2025/QH15` | `expiry_date` (null); `expert_review_status=PENDING` |
| `108/2025/QH15` | `expiry_date` (null); `expert_review_status=PENDING` |
| `149/2025/QH15` | `expiry_date` (null); `expert_review_status=PENDING` |
| `09/2026/QH16` | `expiry_date` (null); `expert_review_status=PENDING` |

- Giá trị `expiry_date = null` biểu thị chưa có mốc hết hiệu lực toàn văn được ghi nhận. Quan hệ theo điều khoản và ngoại lệ theo kỳ nằm trong `legal_metadata` khi có dữ liệu đối chiếu.
- Quyền sử dụng dữ liệu và phạm vi áp dụng sản xuất (`rights and applicability review`) vẫn ở trạng thái chờ duyệt (`pending_rights_and_applicability_review`).
