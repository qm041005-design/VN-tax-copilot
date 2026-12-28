from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Tuple
from sqlalchemy.orm import Session

from data_pipeline.parser.chunker import _to_datetime, chunk_ocr_pages
from data_pipeline.registry.hierarchy import get_hierarchy_level, normalize_doc_type
from data_pipeline.registry.models import LegalChunk, LegalDocument
from data_pipeline.registry.repository import normalize_tax_types, sync_parsed_document


def build_stable_chunk_id(
    doc_code: str,
    article_number: str,
    clause_number: str,
    point_letter: str = "",
) -> str:
    """Tạo ID ổn định (deterministic) dựa trên số hiệu văn bản và tọa độ Điều/Khoản/Điểm."""
    code = str(doc_code).strip().upper()
    art = str(article_number or "0").strip().lower()
    clause = str(clause_number or "0").strip().lower()
    point = str(point_letter or "0").strip().lower()
    return f"{code}::D{art}::K{clause}::P{point}"


def build_stable_chunk_ids(doc_code: str, chunks: List[Any]) -> List[str]:
    """Giữ tọa độ gốc và gắn thứ tự O<n> khi cùng tọa độ xuất hiện nhiều lần."""
    base_ids = [
        build_stable_chunk_id(
            doc_code,
            chunk.get("article_number") if isinstance(chunk, dict) else chunk.article_number,
            chunk.get("clause_number") if isinstance(chunk, dict) else chunk.clause_number,
            chunk.get("point_letter") if isinstance(chunk, dict) else chunk.point_letter,
        )
        for chunk in chunks
    ]
    totals = Counter(base_ids)
    occurrences: Counter[str] = Counter()
    stable_ids = []

    for base_id in base_ids:
        if totals[base_id] > 1:
            occurrences[base_id] += 1
            stable_ids.append(f"{base_id}::O{occurrences[base_id]}")
        else:
            stable_ids.append(base_id)

    return stable_ids


CATALOG_PATH = Path(__file__).resolve().parent / "metadata_catalog.json"


def load_metadata_catalog(catalog_path: Path = CATALOG_PATH) -> Dict[str, Dict[str, Any]]:
    """Đọc bảng tra metadata chuẩn (map mã file OCR sang số hiệu thật, ngày hiệu lực, sắc thuế)."""
    if not catalog_path.is_file():
        return {}
    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    return {str(k).strip().upper(): v for k, v in data.items() if isinstance(v, dict)}


def apply_metadata_catalog(raw_meta: Dict[str, Any]) -> Dict[str, Any]:
    """Bù siêu dữ liệu chuẩn cho văn bản khi bản OCR để trống hoặc dùng mã file nội bộ."""
    merged = dict(raw_meta)
    raw_code = str(merged.get("doc_code") or "").strip()
    if not raw_code:
        return merged

    catalog = load_metadata_catalog()
    entry = catalog.get(raw_code.upper(), {})
    reviewed_entry = entry or next(
        (item for item in catalog.values() if item.get("doc_code") == raw_code.upper()),
        {},
    )

    if entry.get("doc_code"):
        merged["doc_code"] = entry["doc_code"]

    raw_title = str(merged.get("title") or "").strip()
    if (not raw_title or raw_title.upper() == raw_code.upper()) and entry.get("title"):
        merged["title"] = entry["title"]

    raw_doc_type = str(merged.get("doc_type") or "").strip().upper()
    if (not raw_doc_type or raw_doc_type == "UNKNOWN") and entry.get("doc_type"):
        merged["doc_type"] = entry["doc_type"]

    if not merged.get("effective_date") and entry.get("effective_date"):
        merged["effective_date"] = entry["effective_date"]

    if not merged.get("expiry_date") and reviewed_entry.get("expiry_date"):
        merged["expiry_date"] = reviewed_entry["expiry_date"]

    if not normalize_tax_types(merged.get("tax_types")) and entry.get("tax_types"):
        merged["tax_types"] = list(entry["tax_types"])

    for field in ("amends_doc_code", "replaces_doc_code", "legal_relations", "applicability"):
        if merged.get(field) is None and field in reviewed_entry:
            merged[field] = reviewed_entry[field]

    return merged


def normalize_doc_metadata(
    raw_meta: Dict[str, Any],
    strict: bool = False,
) -> Dict[str, Any]:
    """Chuẩn hóa và xác thực siêu dữ liệu văn bản pháp luật trước khi nạp registry."""
    raw_meta = apply_metadata_catalog(raw_meta)
    doc_code = str(raw_meta.get("doc_code") or "").strip()
    if not doc_code:
        raise ValueError("Thiếu trường bắt buộc 'doc_code' trong metadata.")

    eff_date = _to_datetime(raw_meta.get("effective_date"))
    exp_date = _to_datetime(raw_meta.get("expiry_date"))
    if eff_date and exp_date and exp_date < eff_date:
        raise ValueError(
            "Ngày hết hiệu lực (expiry_date) không được nhỏ hơn ngày có hiệu lực (effective_date)."
        )

    raw_url = raw_meta.get("source_url")
    source_url = str(raw_url).strip() if raw_url is not None else ""
    if source_url and not source_url.lower().startswith("https://"):
        raise ValueError(
            "Trường 'source_url' phải là đường dẫn hợp lệ bắt đầu bằng 'https://'."
        )

    tax_types = normalize_tax_types(raw_meta.get("tax_types"))

    if strict:
        if eff_date is None:
            raise ValueError("Chế độ strict: thiếu hoặc sai định dạng 'effective_date'.")
        if not source_url:
            raise ValueError("Chế độ strict: thiếu đường dẫn nguồn 'source_url' (https://).")
        if not tax_types:
            raise ValueError("Chế độ strict: thiếu loại thuế 'tax_types' (VD: ['VAT', 'TNDN']).")

    doc_type = normalize_doc_type(raw_meta.get("doc_type"))
    hierarchy_level = raw_meta.get("hierarchy_level") or get_hierarchy_level(doc_type)

    normalized = dict(raw_meta)
    normalized.update(
        {
            "doc_code": doc_code,
            "title": str(raw_meta.get("title") or doc_code).strip(),
            "doc_type": doc_type,
            "hierarchy_level": int(hierarchy_level),
            "source_url": source_url or None,
            "tax_types": tax_types,
            "as_of": raw_meta.get("as_of") or datetime.now(timezone.utc).replace(tzinfo=None),
            "version": str(raw_meta.get("version") or "1.0").strip(),
            "ocr_quality_status": (
                "VERIFIED"
                if str(raw_meta.get("ocr_quality_status") or "RAW").strip().upper() == "VERIFIED_OK"
                else str(raw_meta.get("ocr_quality_status") or "RAW").strip().upper()
            ),
            "expert_review_status": str(raw_meta.get("expert_review_status") or "PENDING").strip().upper(),
        }
    )

    return normalized


def ingest_ocr_document(
    session: Session,
    ocr_pages: List[Dict[str, Any]],
    raw_meta: Dict[str, Any],
    strict: bool = False,
) -> LegalDocument:
    """Chuẩn hóa metadata, xác thực đầu vào, cắt chunk đa trang OCR và đồng bộ (Upsert) vào Registry."""
    document, _ = _ingest_ocr_document(session, ocr_pages, raw_meta, strict)
    return document


def _ingest_ocr_document(
    session: Session,
    ocr_pages: List[Dict[str, Any]],
    raw_meta: Dict[str, Any],
    strict: bool,
) -> Tuple[LegalDocument, Dict[str, Any]]:
    if not isinstance(ocr_pages, list) or not ocr_pages:
        raise ValueError("Danh sách 'ocr_pages' không được rỗng.")

    for page_item in ocr_pages:
        page_val = page_item.get("page") if isinstance(page_item, dict) else None
        if (
            page_val is None
            or isinstance(page_val, bool)
            or not str(page_val).strip().isdigit()
            or int(page_val) <= 0
        ):
            raise ValueError(
                "Mỗi trang OCR phải có số trang PDF hợp lệ ('source_page' / 'page' là số nguyên dương)."
            )

    clean_meta = normalize_doc_metadata(raw_meta, strict=strict)
    parsed_chunks = chunk_ocr_pages(
        pages=ocr_pages,
        doc_code=clean_meta["doc_code"],
        hierarchy_level=clean_meta["hierarchy_level"],
        metadata=clean_meta,
    )
    if not parsed_chunks:
        raise ValueError(
            f"Không trích xuất được điều khoản hợp lệ nào cho văn bản '{clean_meta['doc_code']}'."
        )

    document = sync_parsed_document(
        session=session,
        doc_metadata=clean_meta,
        parsed_chunks=parsed_chunks,
    )
    return document, clean_meta


def ingest_from_json(
    session: Session,
    json_path: str | Path,
    strict: bool = False,
) -> LegalDocument:
    """Đọc file JSON (gồm 'metadata' và 'ocr_pages') và nạp trực tiếp vào Registry."""
    document, _ = _ingest_from_json(session, json_path, strict)
    return document


def _ingest_from_json(
    session: Session,
    json_path: str | Path,
    strict: bool,
) -> Tuple[LegalDocument, Dict[str, Any]]:
    path = Path(json_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "metadata" not in data or "ocr_pages" not in data:
        raise ValueError(
            "File JSON không hợp lệ: cần có đủ 2 khóa 'metadata' và 'ocr_pages'."
        )

    return _ingest_ocr_document(
        session=session,
        ocr_pages=data["ocr_pages"],
        raw_meta=data["metadata"],
        strict=strict,
    )


def audit_document_chunks(doc: LegalDocument, chunks: List[LegalChunk]) -> List[Dict[str, Any]]:
    """Kiểm tra tính ổn định của ID và lập danh sách đoạn thiếu hoặc lỗi trong một văn bản."""
    issues: List[Dict[str, Any]] = []

    if doc.ocr_quality_status != "VERIFIED":
        issues.append(
            {
                "doc_code": doc.doc_code,
                "issue_type": "UNVERIFIED_OCR",
                "detail": f"Trạng thái OCR hiện là '{doc.ocr_quality_status}', chưa hiệu đính (VERIFIED).",
            }
        )

    if doc.effective_date is None:
        issues.append(
            {
                "doc_code": doc.doc_code,
                "issue_type": "MISSING_EFFECTIVE_DATE",
                "detail": "Thiếu ngày có hiệu lực (effective_date).",
            }
        )

    if not doc.source_url or not str(doc.source_url).lower().startswith("https://"):
        issues.append(
            {
                "doc_code": doc.doc_code,
                "issue_type": "MISSING_OR_INVALID_SOURCE_URL",
                "detail": "Thiếu đường dẫn nguồn 'source_url' hoặc không bắt đầu bằng 'https://'.",
            }
        )

    if not doc.tax_types:
        issues.append(
            {
                "doc_code": doc.doc_code,
                "issue_type": "MISSING_TAX_TYPES",
                "detail": "Thiếu danh sách loại thuế áp dụng ('tax_types').",
            }
        )

    seen_ids: set[str] = set()
    article_nums: set[int] = set()

    stable_ids = build_stable_chunk_ids(doc.doc_code, chunks)
    for chunk, stable_id in zip(chunks, stable_ids):

        if stable_id in seen_ids:
            issues.append(
                {
                    "doc_code": doc.doc_code,
                    "stable_id": stable_id,
                    "issue_type": "DUPLICATE_STABLE_ID",
                    "detail": f"Trùng tọa độ đoạn '{stable_id}' (citation: {chunk.citation_path}).",
                }
            )
        seen_ids.add(stable_id)

        if chunk.source_page is None:
            issues.append(
                {
                    "doc_code": doc.doc_code,
                    "stable_id": stable_id,
                    "issue_type": "MISSING_SOURCE_PAGE",
                    "detail": f"Đoạn '{chunk.citation_path}' bị thiếu số trang nguồn (source_page).",
                }
            )

        if not chunk.content or len(chunk.content.strip()) < 10:
            issues.append(
                {
                    "doc_code": doc.doc_code,
                    "stable_id": stable_id,
                    "issue_type": "EMPTY_OR_SHORT_CONTENT",
                    "detail": f"Đoạn '{chunk.citation_path}' có nội dung rỗng hoặc quá ngắn.",
                }
            )

        match = re.match(r"^(\d+)", str(chunk.article_number or ""))
        if match:
            art_num = int(match.group(1))
            if art_num > 0:
                article_nums.add(art_num)

    is_amending_document = any(
        marker in str(doc.title or "").casefold()
        for marker in ("sửa đổi", "sửa đổi, bổ sung", "bổ sung")
    )
    if len(article_nums) >= 2 and not is_amending_document:
        sorted_nums = sorted(article_nums)
        expected = set(range(sorted_nums[0], sorted_nums[-1] + 1))
        missing_articles = sorted(expected - article_nums)
        if missing_articles:
            issues.append(
                {
                    "doc_code": doc.doc_code,
                    "issue_type": "MISSING_ARTICLE_SEQUENCE",
                    "detail": f"Phát hiện thiếu Điều số: {missing_articles}.",
                    "missing_articles": missing_articles,
                }
            )

    return issues


def _iso_or_none(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt is not None else None


def ingest_batch_with_snapshot(
    session: Session,
    batch_dir: str | Path,
    output_dir: str | Path,
    snapshot_version: str,
    strict: bool = False,
) -> Tuple[Path, Path, Dict[str, Any]]:
    """
    Nạp dữ liệu OCR theo từng đợt từ thư mục JSON, xuất:
    1. File snapshot có phiên bản kèm stable_id (phục vụ tích hợp đánh chỉ mục).
    2. File báo cáo danh sách văn bản lỗi và các đoạn thiếu/lỗi.
    """
    batch_path = Path(batch_dir)
    if not batch_path.is_dir():
        raise FileNotFoundError(f"Không tìm thấy thư mục đợt nạp: '{batch_path}'.")

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    json_files = sorted(batch_path.glob("*.json"))
    snapshot_docs: List[Dict[str, Any]] = []
    legal_metadata: Dict[str, Dict[str, Any]] = {}
    failed_documents: List[Dict[str, Any]] = []
    segment_issues: List[Dict[str, Any]] = []
    total_chunks = 0

    for file_path in json_files:
        try:
            doc, metadata = _ingest_from_json(session, file_path, strict)
            chunks = (
                session.query(LegalChunk)
                .filter_by(doc_id=doc.id)
                .order_by(LegalChunk.id.asc())
                .all()
            )
            doc_issues = audit_document_chunks(doc, chunks)
            segment_issues.extend(doc_issues)

            serialized_chunks = []
            stable_ids = build_stable_chunk_ids(doc.doc_code, chunks)
            for c, stable_id in zip(chunks, stable_ids):
                serialized_chunks.append(
                    {
                        "stable_id": stable_id,
                        "article_number": c.article_number,
                        "clause_number": c.clause_number,
                        "point_letter": c.point_letter,
                        "citation_path": c.citation_path,
                        "content": c.content,
                        "source_page": c.source_page,
                        "source_url": c.source_url,
                        "tax_types": c.tax_types or [],
                        "effective_date": _iso_or_none(c.effective_date),
                        "expiry_date": _iso_or_none(c.expiry_date),
                        "status": c.status,
                        "version": c.version,
                    }
                )

            total_chunks += len(serialized_chunks)
            snapshot_docs.append(
                {
                    "source_file": file_path.name,
                    "doc_code": doc.doc_code,
                    "title": doc.title,
                    "doc_type": doc.doc_type,
                    "hierarchy_level": doc.hierarchy_level,
                    "source_url": doc.source_url,
                    "total_pages": doc.total_pages,
                    "tax_types": doc.tax_types or [],
                    "issue_date": _iso_or_none(doc.issue_date),
                    "effective_date": _iso_or_none(doc.effective_date),
                    "expiry_date": _iso_or_none(doc.expiry_date),
                    "amends_doc_code": doc.amends_doc_code,
                    "replaces_doc_code": doc.replaces_doc_code,
                    "status": doc.status,
                    "ocr_quality_status": doc.ocr_quality_status,
                    "expert_review_status": doc.expert_review_status,
                    "version": doc.version,
                    "chunks": serialized_chunks,
                }
            )
            reviewed_fields = {
                field: metadata[field]
                for field in ("legal_relations", "applicability")
                if metadata.get(field)
            }
            if reviewed_fields:
                legal_metadata[doc.doc_code] = reviewed_fields
        except Exception as exc:
            session.rollback()
            failed_documents.append(
                {
                    "source_file": file_path.name,
                    "error": str(exc),
                }
            )

    summary = {
        "snapshot_version": snapshot_version,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "total_files": len(json_files),
        "ingested_documents": len(snapshot_docs),
        "failed_documents": len(failed_documents),
        "total_chunks": total_chunks,
        "total_segment_issues": len(segment_issues),
    }

    snapshot_payload = {
        "summary": summary,
        "documents": snapshot_docs,
    }
    if legal_metadata:
        # Keep clause-level evidence alongside the documents. The backend
        # snapshot importer validates each document against its own schema.
        snapshot_payload["legal_metadata"] = legal_metadata
    issues_payload = {
        "snapshot_version": snapshot_version,
        "created_at": summary["created_at"],
        "failed_documents": failed_documents,
        "segment_issues": segment_issues,
    }

    snapshot_file = out_path / f"snapshot_{snapshot_version}.json"
    issues_file = out_path / f"issues_{snapshot_version}.json"

    snapshot_file.write_text(
        json.dumps(snapshot_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    issues_file.write_text(
        json.dumps(issues_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    return snapshot_file, issues_file, summary
