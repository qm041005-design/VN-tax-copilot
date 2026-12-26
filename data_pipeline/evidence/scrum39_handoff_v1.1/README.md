# SCRUM-39 OCR handoff v1.1

This handoff contains full-document OCR output for 10 official tax/legal documents:

- 10 JSON documents
- 571 total PDF pages
- 2 low-confidence pages, both manually reviewed and accepted

The JSON files are in `documents/`. The schema includes metadata and `ocr_pages`
for every processed page. Low-confidence pages are identified in
`handoff_manifest.json` and `issues_v1.1-scrum39.json`.

All 10 documents have confirmed metadata. Package v1.2 was accepted for internal
OCR handoff using a documented representative-sample approach: 44 representative
pages and two additional low-confidence pages were reviewed at that time.
The human responsible person, reviewer, and approver are all Nguyen Gia Quy,
as confirmed on 2026-12-06; automated validation remains separately identified.
All 571 PDF pages have contiguous, nonempty OCR records and matching source-PDF
page counts.

## SCRUM-48 / SCRUM-58 follow-up review

The follow-up review covers LUAT48_2024 PDF pages 8, 11, and 13-15, and
LUAT109_2025 PDF pages 14-15. The SCRUM-48 review CSV has seven entries; one
entry revisits LUAT109_2025 page 15 after OCR correction. The normalized OCR
documents record the five newly reviewed LUAT48 pages and both reviewed
LUAT109_2025 pages as `verified_ok`; the corrected page 15 text and hash match
the review evidence. There are now 52 unique individually reviewed pages across
the handoff, with 519 pages not individually reviewed. The historical v1.2
package acceptance and its registry snapshot remain unchanged.

The reviewed page manifest is `../scrum48_page_review_v1.csv`; the SCRUM-58
question mapping and OCR evidence are in `../scrum58_review_queue_v1.csv` and
`../scrum58_ocr_verification_v1.md`. A fresh registry snapshot is not included
in this follow-up handoff.

The 519 pages still pending human review were also run through an automated
second-pass extraction/OCR comparison. The initial comparison matched all 519
pages before visual corrections. The current comparison reports 514 matches
and five expected differences on the visually corrected pages; see below.
Per-page output is in `../scrum58_automated_ocr_recheck_v1.csv`. This
reproducibility check does not replace visual review, so pages remain pending
human review. Nguyen Gia Quy is assigned to review them; no completion is
implied by the assignment.

The SCRUM-58 visual correction pass compared the source images for the four
priority provision pages and all 10 pages with OCR confidence below 80. OCR
text was corrected on LUAT67_2025 p7, TT26_2015 p2, TT111_2013 p34, and
ND123_2020 pp. 13 and 113. Page 113 includes the invoice table formulas
`7 = 4 x 5`, `8 = 7 x 6`, and `9 = 7 + 8`. The correction evidence and
source/text hashes are in `../scrum58_ocr_verification_v1.md`. These five pages
remain `pending_human_review`, assigned to Nguyen Gia Quy; no human approval is
implied. The other nine low-confidence form/appendix pages were visually
inspected but not reconstructed from linear OCR and also remain pending.
The latest automated recheck reports 514 matches and five expected text
differences on the corrected pages because the second-pass OCR output is not
manually corrected. The CSV's original-text hashes match the corrected handoff
text hashes for all five pages; the differences do not signify unreviewed
changes to source PDFs.

## Registry batch validation

The strict registry CLI produced
`registry_output/snapshot_v1.2-scrum39.json` and
`registry_output/issues_v1.2-scrum39.json` from all 10 documents. It ingested
10 documents into 1,676 legal chunks with no failed documents. The snapshot
records the full 571-page source count; appendix pages without legal-article
chunks remain represented in the full OCR handoff. The parser
now ignores clause/point headings inside quoted amendment text, and repeated
legal coordinates receive deterministic `::O1`, `::O2`, ... suffixes rather
than losing distinct OCR content. There are no duplicate stable IDs; 28
coordinates have 73 occurrence chunks, mapped by source page in
`registry_output/stable_id_resolution_v1.1-scrum39.json`.

The Article 15 OCR prefix in TT111_2013 is now recognized, and sequence checks
are not applied to amendment documents such as ND70_2025. The final batch has
no duplicate-ID or article-sequence warnings. Repeated-coordinate totals are
28 groups / 73 occurrence chunks.

The 44 representative pages were rechecked against the exact v1.1 OCR text and
accepted; the record, reviewer, timestamp, current OCR hashes, and source image
paths are in `review_v1.1_44_pages.csv`. A known header OCR error on
ND123_2020 page 1 (`743/2020`) was corrected to `123/2020` against the source
PDF image. The final strict batch reports **0 segment issues**.

The snapshot's parser/registry checks are clean. The ND70_2025 page 56 form
structure is validated in `table_validation_nd70_2025_p56.json`: it has 28
columns total (the `STT` row-number column plus 27 columns in the
before-adjustment, after-adjustment, and difference sections). This validates
the layout, not a cell-by-cell transcription of its example values.

## Review and remaining acceptance

- `review_v1.1_44_pages.csv` records the completed v1.1 sample review for all
  44 representative pages across the 10 documents.
- `review_low_confidence/review.csv` records the accepted reviews for the two
  additional low-confidence pages.
- `metadata_review.csv` records the confirmed dates, titles, source URLs, and
  tax types. An empty `expiry_date` means no verified repeal/replacement date
  was provided.
- `package_acceptance_v1.2-scrum39.json` records internal package acceptance
  and its sampling basis.
- Rights and applicability checks remain pending in the source collection
  manifest. This acceptance does not authorize enterprise production
  ingestion.
