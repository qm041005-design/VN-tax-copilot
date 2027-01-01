"""Run a reproducible second-pass OCR comparison for pending handoff pages."""
import argparse
import csv
import difflib
import hashlib
import json
import re
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pymupdf
import pytesseract
from PIL import Image

ASSIGNED_REVIEWER = "Nguyen Gia Quy"


def normalized_alphanumeric(text):
    normalized = unicodedata.normalize("NFC", text).casefold()
    return "".join(character for character in normalized if character.isalnum())


def numeric_tokens(text):
    return re.findall(r"\d+(?:[.,]\d+)*", text)


def compare_text(original, rerun, confidence, min_similarity=0.985, min_confidence=70):
    original_normalized = normalized_alphanumeric(original)
    rerun_normalized = normalized_alphanumeric(rerun)
    similarity = difflib.SequenceMatcher(
        None, original_normalized, rerun_normalized
    ).ratio()
    numbers_match = numeric_tokens(original) == numeric_tokens(rerun)
    reasons = []
    if similarity < min_similarity:
        reasons.append("text_similarity_below_threshold")
    if not numbers_match:
        reasons.append("numeric_tokens_differ")
    if confidence is not None and confidence < min_confidence:
        reasons.append("rerun_confidence_below_threshold")
    return {
        "similarity": similarity,
        "numbers_match": numbers_match,
        "status": "match" if not reasons else "difference",
        "reasons": ";".join(reasons),
    }


def extract_rerun_text(page):
    pixmap = page.get_pixmap(dpi=250, alpha=False)
    image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
    data = pytesseract.image_to_data(
        image,
        lang="vie+eng",
        config="--psm 3",
        output_type=pytesseract.Output.DICT,
        timeout=150,
    )
    lines = {}
    confidences = []
    for index, word in enumerate(data["text"]):
        if word.strip():
            key = (
                data["block_num"][index],
                data["par_num"][index],
                data["line_num"][index],
            )
            lines.setdefault(key, []).append(word)
            confidence = float(data["conf"][index])
            if confidence >= 0:
                confidences.append(confidence)
    text = unicodedata.normalize(
        "NFC", "\n".join(" ".join(words) for words in lines.values())
    )
    mean_confidence = (
        sum(confidences) / len(confidences) if confidences else None
    )
    return text, mean_confidence


def load_manifest(path):
    records = json.loads(path.read_text(encoding="utf-8"))
    return {record["source_id"]: record for record in records}


def build_records(pdf_dir, handoff_dir, manifest_path, tesseract_cmd):
    pytesseract.pytesseract.tesseract_cmd = str(tesseract_cmd)
    manifest = load_manifest(manifest_path)
    results = []
    source_page_total = 0

    for handoff_path in sorted(handoff_dir.glob("*.json")):
        source_id = handoff_path.stem
        if source_id not in manifest:
            raise ValueError(f"No source manifest record for {source_id}")
        source = manifest[source_id]
        pdf_path = pdf_dir / f"{source_id}.pdf"
        if not pdf_path.is_file():
            raise FileNotFoundError(f"Source PDF not found: {pdf_path}")
        source_sha256 = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
        if source_sha256 != source["sha256"]:
            raise ValueError(f"Source PDF hash mismatch for {source_id}")

        handoff = json.loads(handoff_path.read_text(encoding="utf-8"))
        pages = handoff["ocr_pages"]
        if len(pages) != source["total_pages"]:
            raise ValueError(f"Page count mismatch for {source_id}")
        source_page_total += len(pages)
        pending = [
            page for page in pages
            if page.get("quality_status") == "pending_human_review"
        ]
        if not pending:
            continue

        with pymupdf.open(pdf_path) as pdf:
            if len(pdf) != len(pages):
                raise ValueError(f"PDF page count mismatch for {source_id}")
            for record in pending:
                page_number = int(record["page"])
                if page_number < 1 or page_number > len(pdf):
                    raise ValueError(f"Invalid source page {source_id}:{page_number}")
                original_text = record.get("text", "")
                original_hash = hashlib.sha256(
                    original_text.encode("utf-8")
                ).hexdigest()
                base = {
                    "source_id": source_id,
                    "pdf_page": page_number,
                    "extraction_method": record.get("extraction_method", ""),
                    "crosscheck_method": "",
                    "source_pdf_sha256": source_sha256,
                    "original_text_sha256": original_hash,
                    "original_characters": len(original_text),
                    "rerun_text_sha256": "",
                    "rerun_characters": 0,
                    "mean_rerun_confidence": "",
                    "similarity": "",
                    "numeric_tokens_match": "",
                    "crosscheck_status": "error",
                    "reason": "",
                    "human_review_required": "true",
                    "assigned_reviewer": ASSIGNED_REVIEWER,
                }
                try:
                    source_page = pdf[page_number - 1]
                    if record.get("extraction_method") == "native_pdf":
                        rerun_text = unicodedata.normalize(
                            "NFC", source_page.get_text(sort=True).strip()
                        )
                        confidence = None
                        base["crosscheck_method"] = "native_pdf_text_layer"
                    elif record.get("extraction_method") == "tesseract_vie_eng":
                        rerun_text, confidence = extract_rerun_text(source_page)
                        base["crosscheck_method"] = "tesseract_vie_eng_rerun"
                    else:
                        raise ValueError(
                            "Unsupported extraction method: "
                            f"{record.get('extraction_method')}"
                        )
                    comparison = compare_text(
                        original_text, rerun_text, confidence
                    )
                    base.update(
                        rerun_text_sha256=hashlib.sha256(
                            rerun_text.encode("utf-8")
                        ).hexdigest(),
                        rerun_characters=len(rerun_text),
                        mean_rerun_confidence=(
                            round(confidence, 2) if confidence is not None else ""
                        ),
                        similarity=round(comparison["similarity"], 6),
                        numeric_tokens_match=str(comparison["numbers_match"]).lower(),
                        crosscheck_status=comparison["status"],
                        reason=comparison["reasons"],
                    )
                except (
                    OSError,
                    RuntimeError,
                    ValueError,
                    pytesseract.TesseractError,
                ) as error:
                    base["reason"] = f"{type(error).__name__}: {error}"
                results.append(base)
        print(f"{source_id}: compared {len(pending)} pending pages", flush=True)

    return results, source_page_total


def write_results(records, source_page_total, output_csv, summary_json):
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "source_id",
        "pdf_page",
        "extraction_method",
        "crosscheck_method",
        "source_pdf_sha256",
        "original_text_sha256",
        "original_characters",
        "rerun_text_sha256",
        "rerun_characters",
        "mean_rerun_confidence",
        "similarity",
        "numeric_tokens_match",
        "crosscheck_status",
        "reason",
        "human_review_required",
        "assigned_reviewer",
    ]
    with output_csv.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)

    statuses = Counter(record["crosscheck_status"] for record in records)
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "method": (
            "re-extract native PDF text or run second-pass Tesseract vie+eng OCR "
            "against official source PDFs"
        ),
        "tesseract_version": str(pytesseract.get_tesseract_version()),
        "similarity_threshold": 0.985,
        "minimum_rerun_confidence": 70,
        "source_page_total": source_page_total,
        "pages_rechecked": len(records),
        "crosscheck_status_counts": dict(sorted(statuses.items())),
        "all_pages_still_require_human_review": True,
        "human_review_assigned_to": ASSIGNED_REVIEWER,
        "results_csv": str(output_csv),
        "interpretation": (
            "An automated OCR match is reproducibility evidence, not visual "
            "human verification or legal approval."
        ),
    }
    summary_json.parent.mkdir(parents=True, exist_ok=True)
    summary_json.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf-dir", type=Path, default=Path("data_pipeline/local_data"))
    parser.add_argument(
        "--handoff-dir",
        type=Path,
        default=Path("data_pipeline/evidence/scrum39_handoff_v1.1/documents"),
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("data_pipeline/local_data/manifest.json"),
    )
    parser.add_argument(
        "--tesseract",
        type=Path,
        default=Path("tesseract"),
        help="Tesseract executable path",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=Path("data_pipeline/evidence/scrum58_automated_ocr_recheck_v1.csv"),
    )
    parser.add_argument(
        "--summary-json",
        type=Path,
        default=Path("data_pipeline/evidence/scrum58_automated_ocr_recheck_summary_v1.json"),
    )
    args = parser.parse_args()

    records, source_page_total = build_records(
        args.pdf_dir, args.handoff_dir, args.manifest, args.tesseract
    )
    summary = write_results(
        records, source_page_total, args.output_csv, args.summary_json
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if all(
        record["crosscheck_status"] != "error" for record in records
    ) else 1


if __name__ == "__main__":
    raise SystemExit(main())
