import json
from collections import Counter

from data_pipeline.registry.build_snapshot_v23 import (
    CIRCULAR, DECREE, DEFAULT_OUTPUT, HANDOFF, LAW, LAW_09, LAW_108, LAW_149, TAX_LAW, build_snapshot,
)


def test_v23_keeps_existing_ids_and_maps_supplements_to_the_signed_pdfs():
    base_path = DEFAULT_OUTPUT / "snapshot_v2.2.json"
    base = json.loads(base_path.read_bytes())
    snapshot, issues, register = build_snapshot(base_path)
    original = {
        c["stable_id"]: c["content"] for doc in base["documents"] for c in doc["chunks"]
    }
    current = {
        c["stable_id"]: c["content"] for doc in snapshot["documents"] for c in doc["chunks"]
    }
    assert {key: current[key] for key in original} == original
    assert len(current) == snapshot["summary"]["total_chunks"] == 2219
    assert snapshot["summary"]["source_pdf_pages"] == 796
    assert issues["failed_documents"] == issues["segment_issues"] == []

    docs = {doc["doc_code"]: doc for doc in snapshot["documents"]}
    assert len(docs) == 16
    assert docs[DECREE]["total_pages"] == 75
    assert docs[CIRCULAR]["total_pages"] == 21
    for code in (DECREE, CIRCULAR):
        doc = docs[code]
        assert all(1 <= chunk["source_page"] <= doc["total_pages"] for chunk in doc["chunks"])
        assert all(chunk["source_url"] == doc["source_url"] for chunk in doc["chunks"])

    law = docs[LAW]
    assert {int(chunk["article_number"]) for chunk in law["chunks"]} == set(range(1, 11))
    coverage = {chunk["source_page"] for chunk in law["chunks"]}
    assert coverage == set(range(1, 61))
    assert "Điều 29b." in "".join(chunk["content"] for chunk in law["chunks"] if chunk["article_number"] == "1")
    legal = snapshot["legal_metadata"]
    q1 = legal[TAX_LAW]["supporting_sources"][0]
    assert q1["indexed"] and q1["stable_id"] == f"{LAW}::D4::K0::P0"
    assert (q1["source_page"], q1["source_page_end"]) == (32, 33)
    assert q1["pinpoint_pdf_page"] == 33
    assert "xuất khẩu\ntại chỗ" in current[q1["stable_id"]]
    assert legal["109/2025/QH15"]["applicability"][0]["first_tax_year"] == 2026

    assert Counter(row["source_kind"] for row in register["sources"]) == {
        "normative_document": 16, "consolidated_text": 2, "official_qa": 1,
    }
    assert all(row["rights_status"].startswith("pending") for row in register["sources"])
    assert register["ocr_review"]["source_pages"] == 156
    assert register["ocr_review"]["follow_up_flags"] == 109
    assert not any(row["indexed"] and row["source_kind"] != "normative_document" for row in register["sources"])


def test_scrum75_links_the_queue_and_preserves_article_scope_and_effective_dates():
    snapshot, _, register = build_snapshot(DEFAULT_OUTPUT / "snapshot_v2.2.json")
    docs = {doc["doc_code"]: doc for doc in snapshot["documents"]}
    assert snapshot["summary"]["scrum75_missing_page_queue"] == {"total": 335, "unmapped": 0}
    legal = snapshot["legal_metadata"]
    assert [
        sum(row["listed_in_scrum75_queue"] for row in legal[code]["source_review"]["page_mapping"].values())
        for code in (DECREE, CIRCULAR)
    ] == [271, 64]
    for code, articles in [(LAW_108, 53), (LAW_149, 2), (LAW_09, 5)]:
        doc = docs[code]
        assert {int(c["article_number"]) for c in doc["chunks"]} == set(range(1, articles + 1))
        assert {c["source_page"] for c in doc["chunks"]} == set(range(1, doc["total_pages"] + 1))
    assert docs[LAW_09]["effective_date"] == "2026-04-24"
    assert [c["effective_date"] for c in docs[LAW_09]["chunks"]] == ["2026-01-01"] * 3 + ["2026-04-24"] * 2
    d13 = [c for c in docs[LAW_108]["chunks"] if c["article_number"] == "13"]
    assert {c["effective_date"] for c in d13} == {"2026-01-01"}
    assert legal[LAW_108]["legal_relations"][0]["target_doc_code"] == "38/2019/QH14"
    for metadata in legal.values():
        for relation in metadata.get("legal_relations", []):
            if stable_id := relation.get("source_stable_id"):
                assert stable_id in {c["stable_id"] for c in docs[relation["source_doc_code"]]["chunks"]}
    sources = {row["doc_code"]: row for row in register["sources"]}
    assert sources["112/VBHN-VPQH"]["component_doc_codes"] == ["109/2025/QH15", LAW_09]
    assert sources["QA-CHINHPHU-84703"]["archive_status"] == "hash_mismatch_with_handoff_register"
    assert sources["QA-CHINHPHU-84703"]["archive_sha256"] != sources["QA-CHINHPHU-84703"]["reported_sha256"]
    assert len(register["open_source_checks"]) == 3


def test_v23_all_law_ocr_content_is_preserved_across_top_level_boundaries():
    snapshot, _, _ = build_snapshot(DEFAULT_OUTPUT / "snapshot_v2.2.json")
    law = next(doc for doc in snapshot["documents"] if doc["doc_code"] == LAW)
    pages = json.loads((HANDOFF / law["source_file"]).read_bytes())
    raw_lines = [page["text"].strip().splitlines() for page in pages]
    full_text = " ".join(
        line for number, lines in enumerate(raw_lines, 1)
        for index, line in enumerate(lines)
        if index or line.strip(" -") != str(number)
    )
    reconstructed = " ".join([law["preamble"], *(chunk["content"] for chunk in law["chunks"])])
    assert reconstructed.split() == full_text.split()
