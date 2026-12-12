# SCRUM-39 OCR handoff v1.1

This handoff contains full-document OCR output for 10 official tax/legal documents:

- 10 JSON documents
- 571 total PDF pages
- 2 low-confidence pages, both manually reviewed and accepted

The JSON files are in `documents/`. The schema includes metadata and `ocr_pages`
for every processed page. Low-confidence pages are identified in
`handoff_manifest.json` and `issues_v1.1-scrum39.json`.

All 10 documents have confirmed metadata, and the 44 representative pages were
reviewed against the current v1.1 OCR text by Nguyen Gia Quy. Two additional
low-confidence pages have separate accepted reviews. Package v1.2 is accepted
for internal OCR handoff using this documented representative-sample approach.
The human responsible person, reviewer, and approver are all Nguyen Gia Quy,
as confirmed on 2026-12-06; automated validation remains separately identified.
All 571 PDF pages have contiguous, nonempty OCR records and matching source-PDF
page counts. At v1.2 acceptance on 2026-12-06, 525 pages were not individually
reviewed. A later SCRUM-48 follow-up review is recorded below.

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

## SCRUM-48 follow-up review

After v1.2 package acceptance, Nguyen Gia Quy individually reviewed the
selected source pages listed in `scrum48_page_review_v1.csv`: LUAT48_2024 PDF
pages 8, 11, and 13-15, and LUAT109_2025 PDF pages 14-15. Reviewer identity
was confirmed by the user; the evidence records the confirmation time because
the exact review time was not supplied. Six unique pages were added to the
previous sample, and LUAT109_2025 page 15 was reviewed again after its OCR was
corrected. The current handoff therefore has 52 unique individually reviewed
pages and 519 not individually reviewed; package-level acceptance was not
used as page-level evidence.

The LUAT109_2025 page 15 OCR text, text hash, and page-level review record were
updated together. A strict refresh generated
`registry_output/snapshot_v1.3-scrum48.json` and
`registry_output/issues_v1.3-scrum48.json` from all 10 documents. It ingested
571 pages into 1,676 chunks with no failed documents or segment issues.
The existing v1.2 package acceptance remains a historical record; v1.3 has
not been separately reaccepted, and rights/applicability review remains
pending.
