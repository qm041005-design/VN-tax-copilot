import csv
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from data_pipeline.registry.build_integrated_snapshot import build_snapshot


DATA_DIR = Path(__file__).resolve().parents[1]
BASE = DATA_DIR / "local_data/snapshots/snapshot_v2.1-scrum58.json"


def test_v22_preserves_base_and_integrates_checked_sources():
    base = json.loads(BASE.read_bytes())
    integrated, issues = build_snapshot(BASE)
    assert integrated["documents"][:10] == base["documents"]
    assert integrated["summary"]["ingested_documents"] == 12
    assert integrated["summary"]["total_chunks"] == 2028
    assert issues["failed_documents"] == []
    all_chunks = {
        chunk["stable_id"]: chunk for doc in integrated["documents"] for chunk in doc["chunks"]
    }
    assert len(all_chunks) == 2028
    with (DATA_DIR / "evidence/scrum58_review_queue_v1.csv").open(encoding="utf-8-sig", newline="") as review:
        references = list(csv.DictReader(review))
    assert len(references) == 10
    assert all(all_chunks[row["stable_id"]]["source_page"] == int(row["source_page"]) for row in references)

    added = {doc["doc_code"]: doc for doc in integrated["documents"][10:]}
    decree = {chunk["stable_id"]: chunk for chunk in added["181/2025/NĐ-CP"]["chunks"]}
    circular = {chunk["stable_id"]: chunk for chunk in added["69/2025/TT-BTC"]["chunks"]}
    assert len(decree) == 283 and len(circular) == 69
    assert decree["181/2025/NĐ-CP::D25::K0::P0"]["source_page"] == 35
    assert decree["181/2025/NĐ-CP::D26::K2::Pg"]["source_page"] == 36
    assert circular["69/2025/TT-BTC::D10::K3::Pe"]["source_page"] == 15
    assert sum(chunk["source_page"] is not None for chunk in (*decree.values(), *circular.values())) == 17
    assert all("Phụ lục I\nNHÓM HÀNG HÓA" not in chunk["content"] for chunk in circular.values())
    assert [issue["count"] for issue in issues["segment_issues"]] == [271, 64]

    legal = integrated["legal_metadata"]
    assert sum(len(doc.get("legal_relations", [])) for doc in legal.values()) == 16
    for code, expected_pdf in (
        ("181/2025/NĐ-CP", "2025_899 + 900_181-2025-NĐ-CP.pdf"),
        ("69/2025/TT-BTC", "2025_923 + 924_69-2025-TT-BTC.pdf"),
    ):
        pdf = urlparse(legal[code]["source_review"]["pdf_url"])
        assert parse_qs(pdf.query)["file_name"] == [expected_pdf]

    assert legal["109/2025/QH15"]["applicability"][0]["first_tax_year"] == 2026
    assert legal["48/2024/QH15"]["supporting_sources"][0]["source_page"] == 37
    assert added["181/2025/NĐ-CP"]["expiry_date"] is None
    assert all(relation["target_scope"] != "Toàn văn" for relation in legal["181/2025/NĐ-CP"]["legal_relations"])


def test_v22_rejects_modified_base_snapshot(tmp_path):
    modified = tmp_path / "modified.json"
    modified.write_bytes(BASE.read_bytes().replace(b"v2.1-scrum58", b"v2.1-modified", 1))
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        build_snapshot(modified)
