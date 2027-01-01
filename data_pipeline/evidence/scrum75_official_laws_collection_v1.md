# SCRUM-75 official-law collection and missing-page handoff

## 335 missing source-page segments

`scrum75_missing_source_page_queue_v1.csv` contains 335 rows:

- `181/2025/NĐ-CP`: 271 rows.
- `69/2025/TT-BTC`: 64 rows.
- `source_page` is blank for every row.
- `verification_status` is `pending_duyen_verification`.
- `assigned_reviewer` is `Duyen`.

The rows come from the v2.2 integrated snapshot:

- NĐ 181 has 271 `source_page = null` chunks.
- TT 69 has 64 `source_page = null` chunks.

The queue uses `stable_id`, article/clause/point and `citation_path` for
verification. `content_excerpt` is intentionally blank because the source
snapshot's Vietnamese text was double/triple mojibake encoded; the stable IDs
and citation paths remain usable. Duyên should verify each row against the
signed official PDF and fill `source_page`.

The source snapshot's warning records:

- NĐ 181: 271 unverified PDF pages.
- TT 69: 64 unverified PDF pages.

This queue is a coordination artifact, not a completed human verification.

## Official-law collection

| Law | Official record | Signed PDF | SHA-256 | OCR |
|---|---|---|---|---|
| Luật 108/2025/QH15 — Luật Quản lý thuế | [record 216541](https://vanban.chinhphu.vn/?pageid=27160&docid=216541) | [108-qh15.signed.pdf](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/01/108-qh15.signed.pdf) | `c1128f09f90b43d509fc75067caa5ad734a8773c2f82f4fdf46d54592107ae72` | 65 pages, Tesseract 5.5.4 `vie+eng`, PSM 3, 250 DPI |
| Luật 149/2025/QH15 — sửa đổi, bổ sung một số điều của Luật Thuế giá trị gia tăng | [record 216588](https://vanban.chinhphu.vn/?pageid=27160&docid=216588) | [luat149.signed.pdf](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/01/luat149.signed.pdf) | `5c9ee94f7139165174b437e042dcd9385d6d146bcee1fa4889a0f10ef7177183` | 2 pages, Tesseract 5.5.4 `vie+eng`, PSM 3, 250 DPI |

The local PDFs in `data_pipeline/local_data` match both hashes above.

OCR output:

- `scrum75_ocr_v1/LUAT108_2025/`: 65 page text files, full text and JSON.
- `scrum75_ocr_v1/LUAT149_2025/`: 2 page text files, full text and JSON.

Review flags:

- Luật 108 page 1: stamp/color-ink review flag.
- Luật 108 page 65: final signature/stamp review flag.
- Luật 149 page 1: stamp/color-ink review flag.
- Luật 149 page 2: final signature/stamp review flag and low OCR legibility.

These flags require human/source-image review; OCR output is not legal
verification.

## Luật 09/2026/QH16 verification

The exact official search query
`https://vanban.chinhphu.vn/?pageid=473&q=09%2F2026%2FQH16`
returned `Không tìm thấy văn bản này`.

No official record ID or signed PDF was found on the Government document
portal. Therefore:

- No OCR collection was performed for `09/2026/QH16`.
- The Jira number should be rechecked with Thanh before treating it as an
  official law number.
- A possible typo or a proposed/draft law number must not be converted into an
  official record without a Government record/PDF.

## Handoff status

- 335 missing-page rows are ready for Duyên coordination.
- 108/149 official PDFs and OCR are collected.
- 09/2026/QH16 remains unverified and blocked on number/source confirmation.
