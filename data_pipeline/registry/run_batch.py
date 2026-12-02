"""CLI entrypoint for batch legal OCR ingestion and versioned snapshot export."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from data_pipeline.registry.ingestor import ingest_batch_with_snapshot
from data_pipeline.registry.models import Base


def _resolve_db_url(db_arg: str, reset_db: bool = False) -> str:
    if "://" in db_arg:
        return db_arg
    db_path = Path(db_arg)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if reset_db and db_path.exists():
        db_path.unlink()
    return f"sqlite:///{db_path.resolve().as_posix()}"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m data_pipeline.registry.run_batch",
        description="Ingest a directory of OCR legal JSON files into the registry DB and export versioned snapshot + issues reports.",
    )
    parser.add_argument(
        "--batch-dir",
        default="data_pipeline/local_data/scrum39_handoff/documents",
        help="Directory containing input OCR JSON files.",
    )
    parser.add_argument(
        "--output-dir",
        default="data_pipeline/local_data/snapshots",
        help="Directory to write snapshot_<version>.json and issues_<version>.json.",
    )
    parser.add_argument(
        "--db",
        default="data_pipeline/local_data/legal_registry.db",
        help="SQLite file path or full SQLAlchemy database URL.",
    )
    parser.add_argument(
        "--version",
        default="v1.0-scrum39",
        help="Snapshot version label (e.g. v1.0, v1.0-scrum39).",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Enable strict metadata validation (requires effective_date, https source_url, tax_types).",
    )
    parser.add_argument(
        "--reset-db",
        action="store_true",
        help="Delete existing local SQLite DB file before ingesting.",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    args = build_parser().parse_args(argv)
    batch_dir = Path(args.batch_dir)
    if not batch_dir.is_dir():
        print(f"[ERROR] Batch directory not found: {batch_dir}", file=sys.stderr)
        return 1

    db_url = _resolve_db_url(args.db, reset_db=args.reset_db)
    engine = create_engine(db_url)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()

    try:
        snap_file, issues_file, summary = ingest_batch_with_snapshot(
            session=session,
            batch_dir=batch_dir,
            output_dir=args.output_dir,
            snapshot_version=args.version,
            strict=args.strict,
        )
    finally:
        session.close()
        engine.dispose()

    output = {
        "summary": summary,
        "snapshot_file": str(snap_file),
        "issues_file": str(issues_file),
        "database": args.db,
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
