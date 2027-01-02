"""Import reviewed parser output into the configured legal registry.

--input nhận 1 trong 2 dạng:
  - 1 văn bản: {"document", "chunks", "tax_types", "as_of"}
  - snapshot registry nhóm 5 (run_batch): {"summary", "documents": [...]}, cần thêm --as-of
"""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from app.core.database import SessionLocal
from app.services.legal_ingestion_service import ingest_legal_document

# Trường của registry mà importer không nhận: id/nguồn nội bộ của nhóm 5, status do backend tự tính từ ngày
SNAPSHOT_ONLY = {"chunks", "source_file", "status", "tax_types", "stable_id"}


def snapshot_payloads(snapshot: dict, as_of: str) -> list[dict]:
    """Snapshot nhiều văn bản -> mỗi văn bản 1 payload importer; đoạn thiếu hierarchy_level lấy của văn bản."""
    payloads = []
    for doc in snapshot["documents"]:
        chunks = [{"hierarchy_level": doc["hierarchy_level"],
                   **{k: v for k, v in chunk.items() if k not in SNAPSHOT_ONLY}} for chunk in doc["chunks"]]
        # Chỉ nhận ngoại lệ "áp dụng từ kỳ tính thuế năm X"; legal_relations và loại ngoại lệ khác (tax_year) chưa dùng
        meta = (snapshot.get("legal_metadata") or {}).get(doc["doc_code"], {})
        early = [a for a in meta.get("applicability") or [] if a.get("first_tax_year")]
        payloads.append({"applicability": early, "document": {k: v for k, v in doc.items() if k not in SNAPSHOT_ONLY},
                         "chunks": chunks, "tax_types": doc.get("tax_types") or [], "as_of": as_of})
    return payloads


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--as-of", help="Ngày đối chiếu YYYY-MM-DD, bắt buộc với file snapshot")
    args = parser.parse_args()

    try:
        data = json.loads(args.input.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    if "documents" not in data:
        payloads = [data]
    elif args.as_of:
        payloads = snapshot_payloads(data, args.as_of)
    else:
        parser.exit(1, "File snapshot cần --as-of YYYY-MM-DD.\n")

    failed = 0
    for payload in payloads:  # mỗi văn bản 1 transaction: 1 văn bản lỗi không chặn các văn bản khác
        code = payload.get("document", {}).get("doc_code")
        try:
            with SessionLocal.begin() as db:
                receipt = ingest_legal_document(db, payload)
            print(json.dumps({**asdict(receipt), "doc_code": code}, ensure_ascii=False))
        except ValueError as exc:
            failed += 1
            detail = " | ".join(l.strip() for l in str(exc).splitlines() if "errors.pydantic.dev" not in l)
            print(json.dumps({"doc_code": code, "error": detail}, ensure_ascii=False))
    if failed:
        parser.exit(1, f"{failed}/{len(payloads)} văn bản không nạp được.\n")


if __name__ == "__main__":
    main()
