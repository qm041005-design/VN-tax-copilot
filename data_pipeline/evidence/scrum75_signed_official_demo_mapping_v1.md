# SCRUM-75 signed official PDF demo mapping

This record maps the acceptance-demo provisions to the signed official PDFs
currently selected for the demo. PDF page numbers count from 1.

## Source PDFs and hashes

| Document | Official record | Signed PDF | SHA-256 |
|---|---|---|---|
| Luật 90/2025/QH15 | [214558](https://vanban.chinhphu.vn/?pageid=27160&docid=214558&typegroupid=3) | [90qh.signed.pdf](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/7/90qh.signed.pdf) | `881be3fc0692b9628dc3915eab0b98ffe13a0722a7de36edba1bfecc388de400` |
| Nghị định 181/2025/NĐ-CP | [214336](https://vanban.chinhphu.vn/?pageid=27160&docid=214336) | [181nd.signed.pdf](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/7/181nd.signed.pdf) | `63777bd1640c91598f95ee40e3d793cf9422afc123ae79bb75f83dd183d74157` |
| Thông tư 69/2025/TT-BTC | [214417](https://vanban.chinhphu.vn/?pageid=27160&docid=214417) | [69-btc.signed.pdf](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/7/69-btc.signed.pdf) | `e9f743a8db84b9373ba49b6e82c41defd3a3fce07617f7b8da72dedaba7c8a2f` |

The local PDFs in `data_pipeline/local_data` match all three hashes above.

## Demo mapping

| Demo use | Provision | Signed PDF page(s) | Evidence |
|---|---|---:|---|
| Q1 amendment | Điều 4 Luật 90/2025/QH15, sửa điểm a khoản 1 Điều 9, bổ sung “hàng hóa xuất khẩu tại chỗ” | 33 | `LUAT90_2025.pages.json`, `original_page` 33 |
| Q2 invoice / payment evidence | Nghị định 181 Điều 25 | 32 | `ND181_2025.pages.json`, `original_page` 32 |
| Q2 non-cash payment evidence | Nghị định 181 Điều 26 khoản 1 and khoản 2 opening | 32 | `ND181_2025.pages.json`, `original_page` 32 |
| Q2 non-cash payment evidence | Nghị định 181 Điều 26 khoản 2 continuation | 33–34 | `ND181_2025.pages.json`, `original_page` 33–34 |
| Q2 non-cash payment evidence | Nghị định 181 Điều 26 khoản 3 | 34 | `ND181_2025.pages.json`, `original_page` 34 |
| Q2 foreign-side VAT payment evidence | Thông tư 69 Điều 6 | 4 | `TT69_2025.pages.json`, `original_page` 4 |
| Q2 effective date / replacement | Thông tư 69 Điều 10 khoản 1–2 | 10–11 | `TT69_2025.pages.json`, `original_page` 10–11 |
| Q2 repeal of Circular 26 Article 1 | Thông tư 69 Điều 10 khoản 3 điểm e | 12 | `TT69_2025.pages.json`, `original_page` 12 |
| Q2 implementation / feedback | Thông tư 69 Điều 10 khoản 4 | 13 | `TT69_2025.pages.json`, `original_page` 13 |

## Edition reconciliation

The v2.2 acceptance handoff uses Công báo PDF pages:

- Luật 90 amendment: page 37 (printed page 40).
- Nghị định 181 Điều 25–26: pages 35–37.
- Thông tư 69 Điều 10: pages 13–15.

Those numbers belong to a different PDF edition/page offset from the signed
official PDFs selected for the demo. They must not be mixed with the signed
official mapping above.

## Acceptance prompt limitation

The exact user-facing Q1/Q2/Q3 prompts are not present in the local
`acceptance_3_questions_v2.0-scrum49.md`,
`acceptance_3_questions_v2.1-scrum58.md`, or
`acceptance_3_questions_v2.2.md` artifacts. Jira SCRUM-75 currently has no
comments. Therefore this record maps provisions only; it does not reconstruct
or claim exact acceptance prompt wording.
