# SCRUM-58 OCR verification handoff

## Scope

This record verifies OCR and source evidence used by the acceptance questions
that depend on the 10-document legal corpus. It does not replace human legal
review or mark rights and applicability as approved.

## Verified questions

| ID | Legal source | Verified stable IDs | Source check |
|---|---|---|---|
| Q1 | Luật 48/2024/QH15 | `48/2024/QH15::D9::K1::Pa` | PDF page 8; 4 export-goods groups verified |
| Q2 | Luật 48/2024/QH15 | `48/2024/QH15::D14::K1::Pa` through `K4::P0` | PDF pages 13-15; deduction conditions and limitations verified |
| Q3 | Luật 109/2025/QH15 | `109/2025/QH15::D29::K1::P0`, `109/2025/QH15::D29::K2::P0` | PDF pages 14-15; general effective date and tax-year exception verified |

The supporting invoice decrees remain contextual sources in the corpus; this
review queue does not certify their individual provisions.

## OCR findings

- Luật 48/2024/QH15 page 8 matches the source PDF and contains all 4 export-goods
  groups for the 0% tax rate.
- Luật 48/2024/QH15 pages 13-15 contain a known gazette-header artifact at an
  insertion point on page 13. It does not change the legal meaning of Điều 14.
- Luật 109/2025/QH15 page 15 has a known missing diacritic in the OCR variant;
  the reviewed OCR handoff now records the corrected text
  `kỳ tính thuế năm 2026`, along with the five other page-level corrections.
- The 28-column table structure on Nghị định 70/2025 page 56 is visually
  verified, while example cell values remain outside the scope of cell-by-cell
  transcription.

## Review coverage

The review records contain 44 representative pages, 2 additional low-confidence
pages, and 7 SCRUM-48 follow-up entries. One follow-up entry revisits
LUAT109_2025 page 15 after OCR correction, resulting in **52 unique pages
reviewed out of 571** and **519 pages not individually reviewed**. The seven
follow-up text hashes now match the corresponding handoff OCR pages.

## Automated second-pass comparison

All 519 pages still marked `pending_human_review` were rechecked against their
source PDFs. Eleven native-text pages were re-extracted from the PDF text layer;
508 scanned pages were rendered at 250 DPI and OCRed again with Tesseract
`vie+eng` (PSM 3, version 5.5.3). The initial comparison matched 519/519 before
visual corrections. After the five page corrections below, the latest
comparison reports 514 matches and five differences, all on the corrected pages
listed below. The differences are expected: second-pass OCR was not manually
corrected and therefore does not reproduce the human transcriptions verbatim.
PDF SHA-256 was verified against the source manifest before processing.
Per-page results are in `scrum58_automated_ocr_recheck_v1.csv`; the latest
summary is in `scrum58_automated_ocr_recheck_summary_v1.json`.

This is an automated reproducibility check, not human legal approval. The 519
pages remain `pending_human_review`; a match does not establish legal
correctness or certify numbers/tables. Nguyen Gia Quy is assigned as reviewer
for all 519 pages; assignment does not mark them as reviewed.

## Visual correction pass

The source images were visually compared for the four priority provision pages
and all 10 pages with OCR confidence below 80. OCR corrections were made on
five pages where the source text was clear:

- LUAT67_2025 p7: corrected misread instances of “chi” and clause labels/text
  in Điều 9, including b6 and b7.
- TT26_2015 p2: corrected visible spelling and diacritic errors in the
  amendment text; tax amounts and legal citations were preserved.
- TT111_2013 p34: corrected “đối với”, “giảm trừ gia cảnh”, and the split date
  `15/11/2014`; the 9 million, 108 million, and 3.6 million figures were checked
  against the image.
- ND123_2020 p13: corrected clear OCR errors in the taxi, healthcare, road-toll,
  and invoice-name text.
- ND123_2020 p113: transcribed the invoice-form table headings and formulas
  `7 = 4 x 5`, `8 = 7 x 6`, and `9 = 7 + 8` from the source image.

The corrected page text hashes and source PDF hashes are recorded below to
identify the reviewed versions. This does not constitute Nguyen Gia Quy's
approval; all five records remain `pending_human_review`, assigned to Nguyen
Gia Quy, with `manual_review.result` unset. Those five rows are the expected
differences in the latest automated comparison; their corrected text hashes
match the comparison's `original_text_sha256` values.

| Document | PDF page | Corrected text SHA-256 | Source PDF SHA-256 |
|---|---:|---|---|
| LUAT67_2025 | 7 | `a77894ecebcb54d933b09b4c90ad6949825d56c0492cc59b5318098110bb8904` | `ae706468190afe8d111dd0fccf240e7a980eb002c5d0b5cb1cfe127d92f9c1cd` |
| TT26_2015 | 2 | `c796fb33c8285937ec2f59a2a3940892b3b815f79fd3fc036e1a3b4235ed0980` | `c82351a7f3adb0866cb2ab9b19a60799902c04c599d15d9bcdc78d7210bfd300` |
| TT111_2013 | 34 | `319e027fcf581d808613440bcb17830d25a68bf32a5af96df7d393350b231efa` | `757131141172ebaff7ecd11ca18ee360cb4234c9fe0fab8a738bde4fc59c1522` |
| ND123_2020 | 13 | `65908883bf5386f4431b82b2d7c2dac55aea8f16e083ab5d744f3fbb1b9f790e` | `577e27071365311d6ce0bde7a85330fb6607bac5021a6e884105a051985a6a78` |
| ND123_2020 | 113 | `7aead87717e0d85f74ef2525f532760d5e64679ed4e8e3a008e132ff571a8e2a` | `577e27071365311d6ce0bde7a85330fb6607bac5021a6e884105a051985a6a78` |

The other nine low-confidence pages visually inspected were ND123_2020 pp. 82,
90, 109, 114, 117, and 119; ND70_2025 p. 54; and TT78_2014 pp. 69 and 75.
They are form/appendix pages with dense or blank table layouts, are not mapped
to the acceptance-question citations, and were not reconstructed from the
linear OCR. They remain pending for the assigned human reviewer.

## Source synchronization

The handoff must keep the following artifacts aligned:

- normalized OCR document: `data_pipeline/evidence/scrum39_handoff_v1.1/documents/`
- PDF/SHA review record: `data_pipeline/evidence/scrum48_page_review_v1.csv`
- 44-page and low-confidence review records:
  `data_pipeline/evidence/scrum39_handoff_v1.1/review_v1.1_44_pages.csv`
  and `data_pipeline/evidence/scrum39_handoff_v1.1/review_low_confidence/review.csv`
- acceptance mapping:
  `data_pipeline/local_data/snapshots/test_cases_10_mapping_v2.0-scrum49.md`

## Remaining acceptance gates

1. Generate and validate a downstream registry snapshot from this synchronized
   OCR handoff when the registry pipeline is available on the SCRUM-58 branch.
2. Obtain the Nghị định and Thông tư implementing Luật 48/2024/QH15 for the
   payment-by-bank exceptions requested in the deduction case.
3. Confirm expiry-date and replacement/amendment relationships for the 10 source
   documents.
4. Complete rights and applicability review before enterprise ingestion.
5. Do not mark the source handoff as production-ready until item 4 is complete.
