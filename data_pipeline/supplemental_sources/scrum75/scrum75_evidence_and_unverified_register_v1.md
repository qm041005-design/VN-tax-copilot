# SCRUM-75 evidence and unverified-page register

This register separates:

- evidence that has been collected and verified;
- pages that still need source-image or OCR follow-up;
- 335 missing-page segments that require Duyên to fill `source_page`;
- blocked official-source checks.

## Evidence register

| Evidence | Status | Reference |
|---|---|---|
| Luật 108/2025/QH15 official signed PDF | Hash verified | `c1128f09f90b43d509fc75067caa5ad734a8773c2f82f4fdf46d54592107ae72` |
| Luật 108 OCR full-document | 65 pages OCRed | `scrum75_ocr_v1/LUAT108_2025/LUAT108_2025.json` |
| Luật 149/2025/QH15 official signed PDF | Hash verified | `5c9ee94f7139165174b437e042dcd9385d6d146bcee1fa4889a0f10ef7177183` |
| Luật 149 OCR full-document | 2 pages OCRed | `scrum75_ocr_v1/LUAT149_2025/LUAT149_2025.json` |
| 112/VBHN-VPQH official signed PDF | Hash verified | `7be8f6acc114eade6952cbbdfb33e3b6c6574ee819722509b91c5cb2b160d0a7` |
| 112/VBHN OCR full-document | 16 pages OCRed | `scrum75_ocr_v1/VBHN112_2026/VBHN112_2026.json` |
| Official Q&A 84703 HTML | Hash verified | `scrum75_qa_84703.html` |
| Signed official demo mapping | Evidence record | `scrum75_signed_official_demo_mapping_v1.md` |
| 335 missing-page segment queue | 335 rows ready for Duyên | `scrum75_missing_source_page_queue_v1.csv` |
| SCRUM-66 source-image/OCR queue | 156 rows | `scrum66_review_queue_v1.csv` |
| Visual spot-check images | 4 rendered pages | `scrum75_visual_spotcheck/` |
| Luật 09/2026/QH16 official search | Blocked: no official record/PDF | Exact search returned `Không tìm thấy văn bản này` |
| Công văn candidates | Blocked: no confirmed official record/PDF | `11675/BTC-TCT`, `1429/TCT-CS`, `4052/BTC-TCT` |

## Page-level unverified register

`scrum75_unverified_pages_v1.csv` contains:

- 156 SCRUM-66 page rows from `scrum66_review_queue_v1.csv`;
- 6 current SCRUM-75 OCR review pages:
  - Luật 108: 1, 65;
  - Luật 149: 1, 2;
  - 112/VBHN: 15, 16;
- 1 blocked official-source row for `09/2026/QH16`.

The CSV fields distinguish:

- `source_image_status`: source-image verified or not spot-checked;
- `ocr_follow_up`: OCR signal/follow-up open;
- `human_review_status`: completed by user confirmation or pending;
- `verification_status`: primary status for the page;
- `evidence_path`: supporting evidence file.

For SCRUM-66 rows:

- `human_review_status` is preserved from the queue.
- `verification_status` is derived from `assistant_visual_spot_check` and
  `needs_human_follow_up`.
- A follow-up signal is not a claim that human review is still pending.
- `source_image_status` is exact from the queue; the queue's 28
  `spot_checked` rows are not the same as the SCRUM-66 summary's 33
  source-image visual-review pages.

For current SCRUM-75 OCR pages:

- Source-image verified rows are based on rendered local pages.
- Pending source-image rows are not visually checked.
- OCR follow-up remains open where the OCR pipeline flagged the page.

## 335 missing-page segments

`scrum75_missing_source_page_queue_v1.csv` contains 335 rows:

- 271 NĐ 181 segments;
- 64 TT 69 segments.

These are segment-level rows, not a PDF-page list. Duyên must verify each
segment against the signed official PDF and fill `source_page`.

The queue currently has:

- 335 blank `source_page`;
- 335 `pending_duyen_verification`;
- 335 assigned reviewer `Duyen`.

## Handoff

- Evidence files are persistent in `data_pipeline/evidence`.
- Page-level statuses are machine-readable in
  `scrum75_unverified_pages_v1.csv`.
- Segment-level missing pages are machine-readable in
  `scrum75_missing_source_page_queue_v1.csv`.
- `09/2026/QH16` remains blocked on official record/PDF confirmation.
