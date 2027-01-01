# SCRUM-75 sample collection and OCR quality

## Sample collection

### Official Q&A HTML

- Source: [Giải đáp chính sách Online 84703](https://chinhsachonline.chinhphu.vn/tu-2026-tien-luong-tien-cong-tinh-thue-thu-nhap-ca-nhan-theo-quy-dinh-nao-84703.htm)
- Title: `Từ 2026, tiền lương, tiền công tính thuế thu nhập cá nhân theo quy định nào?`
- Local HTML: `data_pipeline/evidence/scrum75_qa_84703.html`
- SHA-256: `2e32d577bfdb30acbd4470fc841e16fe9a4de6919f7b11b4ec0143775487bd5d`
- This is an official HTML Q&A page, not a PDF. OCR is not applicable.

### Official consolidated document

- Source record: [218215](https://vanban.chinhphu.vn/?pageid=27160&docid=218215)
- Document: `112/VBHN-VPQH`, Luật Thuế thu nhập cá nhân
- Signed PDF: [112-vbhn-vpqh.pdf](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/5/112-vbhn-vpqh.pdf)
- Local PDF: `data_pipeline/local_data/VBHN112_2026.pdf`
- SHA-256: `7be8f6acc114eade6952cbbdfb33e3b6c6574ee819722509b91c5cb2b160d0a7`
- OCR output: `data_pipeline/evidence/scrum75_ocr_v1/VBHN112_2026/`
- OCR: Tesseract 5.5.4 `vie+eng`, PSM 3, 250 DPI.

### Công văn sample

The following candidate công văn numbers were searched on the Government
document portal:

- `11675/BTC-TCT`
- `1429/TCT-CS`
- `4052/BTC-TCT`

The search pages did not return a confirmed official record/PDF for any
candidate. The portal search UI remained in `Đang tìm kiếm` or returned no
confirmed result, and browser navigation was aborted by the network.

No công văn PDF was collected as official evidence. This remains blocked
until Thanh confirms the exact công văn number and the official record/PDF
location.

## OCR and page quality

| Document | PDF pages | OCR mean confidence | Pages below 80 | Article headings found | Table indicators |
|---|---:|---:|---:|---:|---|
| Luật 108/2025/QH15 | 65 | 95.01 | 0 | 54 headings, range 1–70 | No `STT`/tab; `|` appears on 31 pages, likely OCR artifact, not proof of a table |
| Luật 149/2025/QH15 | 2 | 91.11 | 0 | 6 headings, range 1–15; amendment references create headings 5/9/12/15 | No `STT`, tab, pipe or visible table |
| 112/VBHN-VPQH | 16 | 88.97 | 1 | 29 headings, range 1–29 | Page 8 has a visible progressive-tax table |

### 108/149

- 108 has 65 PDF pages and 65 OCR page records.
- 149 has 2 PDF pages and 2 OCR page records.
- 108 page 1 and page 65 have stamp/signature review flags.
- 149 page 1 has a stamp/color-ink review flag.
- 149 page 2 has a final signature/stamp review flag.
- 149 page 2 OCR starts with `tì WAEai3 nô nel)` garbage, but the visible
  source image shows the legal text and signature. The OCR text should not be
  treated as authoritative for that page.
- 108 page 65 source image visibly contains the final signature/stamp area.
- No actual table indicator (`STT`, tab-separated table or clear table grid)
  was found in 108/149 OCR text. The pipe characters in 108 text are OCR
  artifacts and do not prove a table.

### 112/VBHN

- 112/VBHN has 16 PDF pages and 16 OCR page records.
- Page 8 source image visibly contains the progressive-tax table:
  5 tax brackets, annual/monthly taxable income columns and tax rates.
- OCR page 8 contains the table values, but also vertical-bar artifacts:
  `30 -|` and `| 35`.
- The source image confirms the table values; the OCR vertical bars are
  artifacts, not legal values.
- Page 15 has a stamp/color-ink review flag.
- Page 16 has 0 OCR characters and confidence 0.0; the source image is a
  final signature/stamp page. It should remain a human/source-image review
  item, not an OCR-text authority.

## Visual spot-check files

Local rendered pages:

- `scrum75_visual_spotcheck/VBHN112_p08.png`
- `scrum75_visual_spotcheck/VBHN112_p16.png`
- `scrum75_visual_spotcheck/LUAT149_p02.png`
- `scrum75_visual_spotcheck/LUAT108_p65.png`

These images support the table/signature conclusions above.
