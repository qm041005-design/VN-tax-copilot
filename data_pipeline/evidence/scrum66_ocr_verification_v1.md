# SCRUM-66 source and OCR verification handoff

## Scope and status

Collected the two official documents requested by SCRUM-66 and the amendment
source needed for Q1: Nghị định 181/2025/NĐ-CP (75 pages), Thông tư
69/2025/TT-BTC (21 pages), and Luật 90/2025/QH15 (60 pages). OCR was run
locally with Tesseract 5.5.4, `vie+eng`, at 250 DPI. Per the user's
confirmation that Nguyễn Gia Quy completed the human review, all 156 queue
rows now record `Nguyen Gia Quy` in `human_review_status`; the reviewer
assignment is unchanged. The OCR page records retain their extraction
`quality_status`; the review queue is authoritative for reviewer attribution.
Zero quarantined pages refers only to the extractor's checks.

## Official sources and page mapping

| Document | Official record | PDF | SHA-256 | Cited provisions / PDF pages |
|---|---|---|---|---|
| Luật 90/2025/QH15 | [Government record 214558](https://vanban.chinhphu.vn/?pageid=27160&docid=214558&typegroupid=3) | [Signed PDF](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/7/90qh.signed.pdf) | `881be3fc0692b9628dc3915eab0b98ffe13a0722a7de36edba1bfecc388de400` | Điều 4 amends point a, clause 1, Article 9 of the VAT Law: p. 33 |
| Nghị định 181/2025/NĐ-CP | [Government record 214336](https://vanban.chinhphu.vn/?pageid=27160&docid=214336) | [Signed PDF](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/7/181nd.signed.pdf) | `63777bd1640c91598f95ee40e3d793cf9422afc123ae79bb75f83dd183d74157` | Điều 17–18: pp. 18–21; Điều 24–27: pp. 30–35 |
| Thông tư 69/2025/TT-BTC | [Government record 214417](https://vanban.chinhphu.vn/?pageid=27160&docid=214417) | [Signed PDF](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/7/69-btc.signed.pdf) | `e9f743a8db84b9373ba49b6e82c41defd3a3fce07617f7b8da72dedaba7c8a2f` | Điều 4: pp. 3–4; Điều 10: pp. 10–13 |

The page numbers above are PDF page numbers, counted from 1. The source PDF
hashes and full-document page counts are also recorded in
[`ocr_pilot_manifest.json`](ocr_pilot_manifest.json). Page-mapped OCR is in
[`LUAT90_2025.pages.json`](LUAT90_2025.pages.json),
[`ND181_2025.pages.json`](ND181_2025.pages.json) and
[`TT69_2025.pages.json`](TT69_2025.pages.json).

## OCR corrections supported by source-image comparison

The following obvious OCR transcriptions were corrected against the cited
source images. No other page text was edited as part of this correction pass.

| Document | PDF page | Correction | Corrected page-text SHA-256 |
|---|---:|---|---|
| Nghị định 181/2025/NĐ-CP | 1 | Corrected readable header, document title, legal references and punctuation against the official image | `15b2f8ef90c38ecb8fc513748d12a38267e53c5de07b5fccae3c419276ac4d5a` |
| Nghị định 181/2025/NĐ-CP | 2 | Restored omitted numbered lead-in and corrected clear OCR errors against the official image | `b8e961a0e5502b0bb26e93107d3484a5160c1f3cc7d5f8a89d7541918a7cc6a0` |
| Nghị định 181/2025/NĐ-CP | 3 | Corrected clear OCR errors in exemption categories and financial-service definitions against the official image | `a5a417fc4e1202e434a50e395944563cbc03bb6cb98c5a7cfe3f7e672a688bcb` |
| Nghị định 181/2025/NĐ-CP | 4 | Corrected clear OCR errors in financial, funeral-service and public-construction provisions against the official image | `0f19379a793e366da389bd496e9fd667f1f1431ea1e6a342ef02809eb5d38f70` |
| Nghị định 181/2025/NĐ-CP | 5 | Corrected clear OCR errors in education, publishing and import provisions against the official image | `f359c9e465bbfa73dbfd9d4fe7314d3ff8e7710c5d314b2353a7ebcc82e9bb5c` |
| Nghị định 181/2025/NĐ-CP | 6 | Corrected OCR artifacts in machinery, aid and technology-transfer provisions against the official image | `392422cef850174d843f32d2cedc55e7f8102aa7259ea5f8f8ef16ec0cf31505` |
| Nghị định 181/2025/NĐ-CP | 7 | Corrected clear spelling and punctuation errors in technology-transfer and export provisions | `fcfc58d36c170ee62d0b9f7f3c323995d32fcab9c4bac5f8d845e33a3ff1125a` |
| Nghị định 181/2025/NĐ-CP | 8 | Corrected chapter and section headings plus clear OCR errors against the official image | `0c8221f047666595403f937105b0e8de1c313ad61793010968ae30d4f05cb9b8` |
| Nghị định 181/2025/NĐ-CP | 9 | Corrected clear punctuation and diacritic errors in Articles 6–7 against the official image | `54fd62207c222e1913968d1d552ac7f61f1384f1d69639f4af02087a1223d6ee` |
| Nghị định 181/2025/NĐ-CP | 10 | Corrected clear OCR errors in promotional-pricing provisions against the official image | `8460b44fa9d166ff260d0b200cf91e45328010c1e7096948c6375f172b8166b3` |
| Nghị định 181/2025/NĐ-CP | 12 | Corrected clear OCR errors in Articles 8–10, including the m² notation and Article 9 formula | `68e3e2579dbac183cb561af6dabc200e9ec976eaf694b1c8f1bda5fa01275f60` |
| Nghị định 181/2025/NĐ-CP | 13 | Corrected clear OCR errors in Articles 10–11, including typos and stray characters | `148607f13aa929c6eb43b2020ca07f1ffbcb1b5609d0c553aef10c1ce70a7bc0` |
| Nghị định 181/2025/NĐ-CP | 14 | Corrected clear OCR errors and transcribed both tax formulas from the source image | `d148ab08e1c72dab4e57d41420cd144f41a138032b6e473ef7c9bcb009f90b3d` |
| Nghị định 181/2025/NĐ-CP | 15 | Corrected clear OCR errors in Articles 12–14 against the official image | `0ac04b33e9a35ce4483361cea643ee67cc35196751f7d530db0cbaf0febda405` |
| Nghị định 181/2025/NĐ-CP | 16 | Corrected clear OCR errors in the section heading and Articles 15–16 | `137f7c6df6481b0313caf54886a1bb762c0eb8e8c8fee7054f971c85c0b1074c` |
| Nghị định 181/2025/NĐ-CP | 17 | Corrected clear OCR errors in Articles 16–17 against the official image | `22a3e6935fbc206601361e016ad13bdfdc38f5832ddc9d8e0a44b84ce17851b7` |
| Nghị định 181/2025/NĐ-CP | 32 | `chuyên` → `chuyển` | `8807129569042a7ff958c8fb7c7e592e7c50e79216cdcb51fd5d3e99453a724e` |
| Nghị định 181/2025/NĐ-CP | 33 | `cỗ phiếu` → `cổ phiếu`; `tiên mặt` → `tiền mặt` | `f2bc90004a5190f1cb10303b4ff8f801c2e326454a9325701bbbc47989613bc1` |
| Nghị định 181/2025/NĐ-CP | 34 | `chuyên` → `chuyển` | `c4ee29c63696d3c914cec721edfdbcf8f378ac2518acace252a6308a6698903f` |
| Thông tư 69/2025/TT-BTC | 12 | `28/2014/TT-BTC` → `78/2014/TT-BTC` | `737e0b208e5398eb094bd0ea1c46de2f2b31f19a82a33dfaba7f297351e871c0` |

These are OCR transcription corrections, not a legal interpretation or a
certification of the documents' current applicability. Pages 6–10 of
Nghị định 181 were also checked against their source images in this pass.
Their corrections address clear OCR artifacts in the listed provisions;
uncertain marks were not transcribed.

## Q1 source found in Duyên's GitHub contribution

Duyên (`tduyen7305-hash`) authored [PR #5](https://github.com/qm041005-design/VN-tax-copilot/pull/5).
Its [acceptance source note](https://github.com/qm041005-design/VN-tax-copilot/blob/846b8204ad58406b3d6b677dcaf002346f6ec8dd/data_pipeline/local_data/snapshots/acceptance_3_questions_v2.0-scrum49.md)
labels Q1 “Tra cứu điều khoản — Thuế suất 0%” and maps the base question to
`48/2024/QH15::D9::K1::Pa`, PDF page 8. This confirms the topic/source mapping
relevant to SCRUM-66; the artifact contains the Q1 heading and evidence mapping,
not the full verbatim user-facing prompt.

Duyên's later [v2.1 handoff](https://github.com/qm041005-design/VN-tax-copilot/blob/846b8204ad58406b3d6b677dcaf002346f6ec8dd/data_pipeline/local_data/snapshots/acceptance_3_questions_v2.1-scrum58.md)
and [v2.2 handoff](https://github.com/qm041005-design/VN-tax-copilot/blob/846b8204ad58406b3d6b677dcaf002346f6ec8dd/data_pipeline/local_data/snapshots/acceptance_3_questions_v2.2.md)
record the relevant amendment: Điều 4 Luật 90/2025/QH15 changes point a,
clause 1, Article 9 to add “hàng hóa xuất khẩu tại chỗ”, effective from
1 July 2025. The official Luật 90 PDF page 33 was OCRed and visually checked
against the source image; the amendment text is present there. Nghị định 181
Điều 17–18 provides implementing categories and conditions, but it does not
replace the amended primary-law provision. The updated Q1 expectation in v2.2
is to retrieve the amendment or clearly report the missing indexed segment.

## Review coverage and open items

The assistant visually spot-checked Luật 90 PDF p. 33; Nghị định 181 PDF
pp. 1–10, 12–18 and 30–35; and Thông tư 69 PDF pp. 3–4 and 10–13 (33 pages
total). The remaining 123 pages were not individually spot-checked. The
page 1 check corrected OCR errors in the readable header and title; uncertain
receipt-stamp marks were left untranscribed. The page 2 check restored a numbered lead-in omitted by OCR. Page 3 corrections
cover the exemption categories and financial-service definitions; page 4
corrections cover additional finance and public-service provisions. Page 5
corrections cover education, publishing and import provisions. Pages 6–10
correct clear OCR errors in machinery, aid, technology-transfer, export,
chapter/section headings, and promotional-pricing text. Page 12 corrections
cover real-estate tax provisions, m² notation and the Article 9 formula.
Page 13 corrections cover typo and diacritic errors in Articles 10–11. Page
14 corrections cover transportation, travel, pawn-service, publishing and
printing terms, plus two formulae. Page 15 corrections cover telecommunications, foreign-supplier and tax-principle
wording. Page 16 corrections cover the tax-timing heading, import/export terms
and telecommunications punctuation. Page 17 corrections cover typos and
diacritics in the electricity, water, insurance and property sections. All 156 pages are assigned to reviewer
Nguyễn Gia Quy and are recorded as reviewed by him per the user's
confirmation, including the 28 AI spot-checked pages. No per-page human-review
notes or dispositions were supplied. The page-level queue is
[`scrum66_review_queue_v1.csv`](scrum66_review_queue_v1.csv).

Additionally, an AI cross-check was run on all 156 source-page images using
Tesseract 5.5.4 `vie+eng`, PSM 6 at 250 DPI, then compared with the initial PSM
3 OCR. It found 126 pages meeting at least one follow-up signal (normalized
character similarity below 0.95, numeric-token mismatch, or second-pass
confidence below 80); 30 pages had no such signal. A difference between OCR
passes is not proof that either transcript is wrong, and the second pass uses
the same OCR engine, so no page is declared human-verified from this test.
Per-page comparisons and missing/extra number tokens are in
[`scrum66_ai_review_v1.json`](scrum66_ai_review_v1.json). The AI pass is
recorded as performed by Copilot AI; Nguyễn Gia Quy remains the assigned human
reviewer, not the person who performed this AI pass. Of the 126 initially
flagged pages, 28 have AI source-image spot-checks; 16 flags were resolved
after image comparison and correction. Per-page OCR-comparison conclusions are
recorded for the other 98 flagged pages using the stored PSM 3/PSM 6
similarity, number-token differences and confidence. Those 98 conclusions
explicitly state that the source image was not inspected in this continuation;
no OCR text was changed based only on OCR-pass differences. The 126 flags
was the initial signal count; 110 follow-up flags remain open in the current
queue. These are OCR signals, not a claim that human review is still pending.

The source mapping and amendment for Q1 are now evidenced from Duyên's project
handoffs and the official Law 90 source. SCRUM-66's exact user-facing prompt
still is not present in the GitHub artifact, so only the Q1 topic and cited
provisions—not an unseen prompt wording—are recorded here. See
[`scrum58_ocr_verification_v1.md`](scrum58_ocr_verification_v1.md) for the
earlier OCR handoff and [`README.md`](../ocr/README.md) for the OCR catalog.
For the signed official PDF demo mapping selected during SCRUM-75
continuation, see
[`scrum75_signed_official_demo_mapping_v1.md`](scrum75_signed_official_demo_mapping_v1.md).
