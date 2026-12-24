"""Combine the published base snapshot with checked SCRUM-59 text sources."""

import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

from data_pipeline.parser.chunker import chunk_legal_document
from data_pipeline.registry.ingestor import build_stable_chunk_ids
from data_pipeline.registry.report_coverage import build_report


DATA_DIR = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = DATA_DIR / "local_data/snapshots"
SOURCE_DIR = DATA_DIR / "supplemental_sources/scrum59"
CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _read_checked(path: Path, expected_hash: str) -> bytes:
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != expected_hash:
        raise ValueError(f"SHA-256 mismatch: {path.name}")
    return raw


def build_snapshot(base: Path) -> tuple[dict, dict]:
    manifest = json.loads((SOURCE_DIR / "manifest.json").read_bytes())
    review = json.loads((SOURCE_DIR / "integration_v2.2.json").read_bytes())
    snapshot = json.loads(_read_checked(base, review["base_normalized_sha256"]))
    summary = snapshot["summary"]
    if summary["snapshot_version"] != review["base_snapshot_version"]:
        raise ValueError("Unexpected base snapshot version")
    if summary["failed_documents"] or summary["total_segment_issues"]:
        raise ValueError("Base snapshot has unresolved batch issues")

    documents = snapshot["documents"]
    source_codes = {item["doc_code"] for item in documents}
    legal_metadata = snapshot.setdefault("legal_metadata", {})
    issues = []
    for source in manifest["sources"]:
        code = source["doc_code"]
        if code in source_codes:
            raise ValueError(f"Duplicate document: {code}")
        source_codes.add(code)
        checked = review["sources"][code]
        if not source["source_url"].startswith("https://") or not checked["pdf_url"].startswith("https://"):
            raise ValueError(f"Missing HTTPS source: {code}")
        raw = _read_checked(SOURCE_DIR / source["source_text"], source["normalized_text_sha256"])
        content = CONTROL_CHARS.sub(" ", unicodedata.normalize("NFC", raw.decode("utf-8")))
        chunks = chunk_legal_document(content, code, hierarchy_level=source["hierarchy_level"])
        if len(chunks) != checked["article_chunk_count"]:
            raise ValueError(f"{code}: expected {checked['article_chunk_count']} article chunks, got {len(chunks)}")

        ids = build_stable_chunk_ids(code, chunks)
        pages = {f"{code}::{key}": page for key, page in checked["chunk_start_pages"].items()}
        if pages.keys() - set(ids) or any(not 1 <= page <= checked["pdf_pages"] for page in pages.values()):
            raise ValueError(f"{code}: invalid PDF page mapping")

        shared = {
            "source_url": source["source_url"],
            "tax_types": source["tax_scopes"],
            "effective_date": source["effective_date"],
            "expiry_date": None,
            "status": source["status"],
            "version": source["version"],
        }
        serialized_chunks = [
            {
                **shared,
                **{field: chunk[field] for field in (
                    "article_number", "clause_number", "point_letter", "citation_path", "content"
                )},
                "stable_id": stable_id,
                "source_page": pages.get(stable_id),
            }
            for stable_id, chunk in zip(ids, chunks, strict=True)
        ]
        documents.append({
            **shared,
            **{field: source[field] for field in (
                "doc_code", "title", "doc_type", "hierarchy_level", "issuer", "issue_date"
            )},
            "source_file": source["source_text"],
            "total_pages": checked["pdf_pages"],
            "ocr_quality_status": "NEEDS_REVIEW",
            "expert_review_status": "PENDING",
            "chunks": serialized_chunks,
        })
        legal_metadata.setdefault(code, {})["source_review"] = {
            "source_commit": review["source_commit"],
            "normalized_text_sha256": source["normalized_text_sha256"],
            "pdf_url": checked["pdf_url"],
            "verified_chunk_pages": len(pages),
            "unverified_chunk_pages": len(chunks) - len(pages),
        }
        if len(pages) < len(chunks):
            issues.append({
                "doc_code": code,
                "issue_type": "UNVERIFIED_PDF_PAGES",
                "count": len(chunks) - len(pages),
                "detail": "TXT từ bản DOC không giữ trang PDF. Chỉ điền trang bắt đầu đã đối chiếu.",
            })

    for code, fields in review["legal_metadata"].items():
        for field, values in fields.items():
            legal_metadata.setdefault(code, {}).setdefault(field, []).extend(values)

    all_ids = Counter(chunk["stable_id"] for item in documents for chunk in item["chunks"])
    if any(count != 1 for count in all_ids.values()):
        raise ValueError("Duplicate stable_id in integrated snapshot")
    metadata_version = {
        "snapshot_version": review["snapshot_version"],
        "created_at": review["created_at"],
    }
    summary.update(
        **metadata_version,
        total_files=len(documents),
        ingested_documents=len(documents),
        total_chunks=len(all_ids),
        total_segment_issues=len(issues),
        input_files_by_format={"ocr_json": len(documents) - len(manifest["sources"]), "gazette_txt": len(manifest["sources"])},
        base_snapshot_version=review["base_snapshot_version"],
        base_normalized_sha256=review["base_normalized_sha256"],
    )
    return snapshot, {**metadata_version, "failed_documents": [], "segment_issues": issues}


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--base", type=Path, default=DEFAULT_OUTPUT / "snapshot_v2.1-scrum58.json")
    cli.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = cli.parse_args()
    snapshot, issues = build_snapshot(args.base)
    version = snapshot["summary"]["snapshot_version"]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    snapshot_path = args.output_dir / f"snapshot_{version}.json"
    issues_path = args.output_dir / f"issues_{version}.json"
    for path, data in ((snapshot_path, snapshot), (issues_path, issues)):
        path.write_bytes(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8") + b"\n")
    report = build_report(snapshot_path, issues_path, None, None)
    (args.output_dir / f"coverage_{version}.md").write_bytes(report.encode("utf-8"))
    print(json.dumps(snapshot["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
