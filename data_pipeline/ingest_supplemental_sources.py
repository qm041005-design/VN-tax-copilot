"""Append the checked SCRUM-59 public-law supplements to the backend database."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import date, datetime, time
from pathlib import Path

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models import LegalChunk, LegalDocument, LegalDocumentTaxScope
from data_pipeline.parser.chunker import chunk_legal_document


ROOT = Path(__file__).resolve().parent / "supplemental_sources" / "scrum59"
CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def read_source(source: dict) -> tuple[str, str]:
    path = ROOT / source["source_text"]
    raw = path.read_bytes()
    actual_hash = hashlib.sha256(raw).hexdigest()
    if actual_hash != source["normalized_text_sha256"]:
        raise ValueError(f"Normalized source hash mismatch: {path.name}")
    text = unicodedata.normalize("NFC", raw.decode("utf-8"))
    text = CONTROL_CHARS.sub(" ", text)
    return text, actual_hash


def as_datetime(value: str | None) -> datetime | None:
    return datetime.combine(date.fromisoformat(value), time.min) if value else None


def prepare(manifest: dict) -> list[tuple[dict, list[dict], str]]:
    prepared = []
    for source in manifest["sources"]:
        text, source_hash = read_source(source)
        metadata = {
            "doc_type": source["doc_type"],
            "effective_date": source["effective_date"],
            "status": source["status"],
            "source_url": source["source_url"],
            "version": source["version"],
        }
        chunks = chunk_legal_document(
            text,
            source["doc_code"],
            hierarchy_level=source["hierarchy_level"],
            metadata=metadata,
        )
        expected = source["expected_chunk_count"]
        if len(chunks) != expected:
            raise ValueError(
                f"{source['doc_code']} parsed into {len(chunks)} chunks; expected {expected}"
            )
        prepared.append((source, chunks, source_hash))
    return prepared


def ingest(manifest: dict, prepared: list[tuple[dict, list[dict], str]]) -> dict:
    inserted: list[dict] = []
    skipped: list[dict] = []
    with SessionLocal() as db, db.begin():
        for source, chunks, source_hash in prepared:
            existing = db.scalar(
                select(LegalDocument).where(LegalDocument.doc_code == source["doc_code"])
            )
            if existing is not None:
                existing_chunks = list(db.scalars(
                    select(LegalChunk).where(LegalChunk.doc_id == existing.id)
                    .order_by(LegalChunk.id)
                ).all())
                document_matches = (
                    existing.title == source["title"]
                    and existing.doc_type == source["doc_type"]
                    and existing.hierarchy_level == source["hierarchy_level"]
                    and existing.issuer == source["issuer"]
                    and existing.source_url == source["source_url"]
                    and existing.issue_date == as_datetime(source["issue_date"])
                    and existing.effective_date == as_datetime(source["effective_date"])
                    and existing.status == source["status"]
                    and existing.version == source["version"]
                )
                chunk_fields = (
                    "article_number", "article_title", "clause_number", "point_letter",
                    "citation_path", "content", "hierarchy_level", "effective_date",
                    "status", "version", "source_url",
                )
                expected_chunk_fields = [
                    {
                        "article_number": chunk["article_number"],
                        "article_title": chunk["article_title"],
                        "clause_number": chunk["clause_number"],
                        "point_letter": chunk["point_letter"],
                        "citation_path": chunk["citation_path"],
                        "content": chunk["content"],
                        "hierarchy_level": source["hierarchy_level"],
                        "effective_date": as_datetime(source["effective_date"]),
                        "status": source["status"],
                        "version": source["version"],
                        "source_url": source["source_url"],
                    }
                    for chunk in chunks
                ]
                chunks_match = len(existing_chunks) == len(expected_chunk_fields) and all(
                    all(getattr(row, field) == expected[field] for field in chunk_fields)
                    for row, expected in zip(existing_chunks, expected_chunk_fields)
                )
                if not document_matches or not chunks_match:
                    raise ValueError(
                        f"Refusing to overwrite conflicting source {source['doc_code']}"
                    )
                skipped.append({"doc_code": source["doc_code"], "chunks": len(existing_chunks)})
                continue

            document = LegalDocument(
                doc_code=source["doc_code"],
                title=source["title"],
                doc_type=source["doc_type"],
                hierarchy_level=source["hierarchy_level"],
                issuer=source["issuer"],
                source_url=source["source_url"],
                issue_date=as_datetime(source["issue_date"]),
                effective_date=as_datetime(source["effective_date"]),
                status=source["status"],
                version=source["version"],
            )
            db.add(document)
            db.flush()
            for chunk in chunks:
                db.add(LegalChunk(
                    doc_id=document.id,
                    article_number=chunk["article_number"],
                    article_title=chunk["article_title"],
                    clause_number=chunk["clause_number"],
                    point_letter=chunk["point_letter"],
                    citation_path=chunk["citation_path"],
                    content=chunk["content"],
                    source_page=chunk["source_page"],
                    source_url=source["source_url"],
                    hierarchy_level=source["hierarchy_level"],
                    effective_date=as_datetime(source["effective_date"]),
                    status=source["status"],
                    version=source["version"],
                ))
            for tax_type in source["tax_scopes"]:
                db.add(LegalDocumentTaxScope(doc_id=document.id, tax_type=tax_type))
            db.flush()
            inserted.append({
                "doc_code": source["doc_code"],
                "chunks": len(chunks),
                "normalized_text_sha256": source_hash,
            })

    return {
        "base_snapshot_version": manifest["base_snapshot_version"],
        "supplement_id": manifest["supplement_id"],
        "inserted": inserted,
        "skipped_existing": skipped,
    }


def main() -> None:
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    prepared = prepare(manifest)
    print(json.dumps(ingest(manifest, prepared), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
