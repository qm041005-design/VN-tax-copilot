"""Build v2.3 from v2.2 and the SCRUM-66 and SCRUM-75 source handoffs."""

import argparse
import csv
import hashlib
import json
import re
import unicodedata
from bisect import bisect_right
from collections import Counter
from difflib import SequenceMatcher
from datetime import date
from pathlib import Path

from data_pipeline.parser.chunker import chunk_legal_document, chunk_ocr_pages, combine_context
from data_pipeline.registry.build_integrated_snapshot import (
    CONTROL_CHARS, DATA_DIR, DEFAULT_OUTPUT, SOURCE_DIR, _read_checked,
)
from data_pipeline.registry.ingestor import build_stable_chunk_ids
from data_pipeline.registry.report_coverage import build_report


HANDOFF = DATA_DIR / "supplemental_sources/scrum66"
SCRUM75 = HANDOFF.with_name("scrum75")
LAW = "90/2025/QH15"
LAW_108 = "108/2025/QH15"
LAW_149 = "149/2025/QH15"
LAW_09 = "09/2026/QH16"
DECREE = "181/2025/NĐ-CP"
CIRCULAR = "69/2025/TT-BTC"
TAX_LAW = "48/2024/QH15"
ISSUERS = {"LUAT": "Quốc hội", "NGHI_DINH": "Chính phủ", "THONG_TU": "Bộ Tài chính"}
RIGHTS_PENDING = "pending_review_before_enterprise_ingestion"


def _fold(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text.casefold()).replace("đ", "d")
    return "".join(character for character in normalized if character.isalnum())


def _pdf_pages(rows: list[dict], total: int) -> list[str]:
    if [row["original_page"] for row in rows] != list(range(1, total + 1)):
        raise ValueError("OCR pages do not cover the signed PDF in order")
    pages = [row["text"].strip() for row in rows]
    if any(not page for page in pages):
        raise ValueError("Empty OCR page in the handoff")
    return pages


def _chunk_start(chunk: dict) -> str:
    content = chunk["content"].partition(": ")[2]
    if chunk["clause_number"] != "0" or chunk["point_letter"]:
        intro = combine_context(chunk["article_intro"], chunk["clause_intro"])
        content = content.removeprefix(intro).strip()
    return _fold(content)


def _page_anchors(doc: dict, pages: list[str], original: dict, overrides: dict) -> dict:
    path = SOURCE_DIR / original["source_text"]
    raw = _read_checked(path, original["normalized_text_sha256"])
    text = CONTROL_CHARS.sub(" ", unicodedata.normalize("NFC", raw.decode("utf-8")))
    parsed = chunk_legal_document(text, doc["doc_code"], hierarchy_level=doc["hierarchy_level"])
    ids = build_stable_chunk_ids(doc["doc_code"], parsed)
    if ids != [chunk["stable_id"] for chunk in doc["chunks"]] or [c["content"] for c in parsed] != [
        c["content"] for c in doc["chunks"]
    ]:
        raise ValueError(f"Supplement no longer matches v2.2: {doc['doc_code']}")
    if overrides.keys() - set(ids) or any(not 1 <= page <= len(pages) for page in overrides.values()):
        raise ValueError(f"Invalid reviewed page override: {doc['doc_code']}")

    offsets, corpus = [], ""
    for page in pages:
        offsets.append(len(corpus))
        corpus += _fold(page)
    ocr_chunks = chunk_ocr_pages(
        [{"page": page, "text": content} for page, content in enumerate(pages, 1)],
        doc["doc_code"], hierarchy_level=doc["hierarchy_level"],
    )
    by_id = dict(zip(build_stable_chunk_ids(doc["doc_code"], ocr_chunks), ocr_chunks, strict=True))

    evidence = {}
    for stable_id, chunk in zip(ids, parsed, strict=True):
        if stable_id in overrides:
            evidence[stable_id] = {"page": overrides[stable_id], "method": "verified_pdf_image"}
            continue
        anchor = _chunk_start(chunk)
        # Match the start of the provision, never a phrase from its middle.
        # Ignore repeated anchors and leave uncertain pages unset.
        for length in (80, 64, 48, 36, 28):
            if len(anchor) < length:
                continue
            key = anchor[:length]
            offset = corpus.find(key)
            if offset >= 0 and corpus.find(key, offset + 1) < 0:
                evidence[stable_id] = {
                    "page": bisect_right(offsets, offset),
                    "method": "unique_normalized_ocr_prefix",
                }
                break
        else:
            candidate = by_id.get(stable_id)
            if candidate:
                ocr_start = _chunk_start(candidate)
                length = min(len(anchor), len(ocr_start), 100)
                if length >= 16 and (
                    anchor[:length] == ocr_start[:length] or
                    (length >= 60 and SequenceMatcher(None, anchor[:length], ocr_start[:length]).ratio() >= 0.92)
                ):
                    evidence[stable_id] = {
                        "page": candidate["source_page"],
                        "method": "matching_legal_coordinate_and_ocr_start",
                    }
    return evidence


def _law_sections(pages: list[str], start_pages: list[int], code: str = LAW) -> tuple[str, list[dict], dict]:
    # Use the reviewed top-level boundaries. OCR may omit an opening quote at
    # the start of a quoted amendment, which makes regex-only splitting unsafe.
    cleaned, starts = [], []
    offset = 0
    for number, page in enumerate(pages, 1):
        starts.append(offset)
        body = re.sub(rf"^\s*{number}[ \t-]*\r?\n", "", page, count=1) + "\n"
        cleaned.append(body)
        offset += len(body)
    boundaries = []
    for article, page in enumerate(start_pages, 1):
        heading = re.search(rf"^[ \t]*(?:Điều|Điền|Diéu)[ \t]+{article}\.", cleaned[page - 1], re.MULTILINE)
        if not heading:
            raise ValueError(f"Article {article} not found on signed PDF page {page}")
        boundaries.append(starts[page - 1] + heading.start())
    text = "".join(cleaned)
    if sorted(set(boundaries)) != boundaries:
        raise ValueError(f"Incorrect top-level boundaries for {code}")

    chunks, ranges = [], {}
    for article, (start, end) in enumerate(zip(boundaries, boundaries[1:] + [len(text)], strict=True), 1):
        # Keep Article 4 together for Q1; split longer articles by PDF page
        # without promoting any quoted heading to a top-level article.
        cuts = [] if code == LAW and article == 4 else [offset for offset in starts if start < offset < end]
        for left, right in zip([start, *cuts], [*cuts, end], strict=True):
            body = text[left:right].strip()
            if body:
                page = bisect_right(starts, left)
                index = len(chunks)
                ranges[index] = [page, bisect_right(starts, right - 1)]
                chunks.append({
                    "article_number": str(article), "clause_number": "0", "point_letter": "",
                    "citation_path": f"Điều {article}, {code}", "content": body, "source_page": page,
                })
    return text[:boundaries[0]].strip(), chunks, ranges


def _source_row(doc: dict, record: dict, kind: str) -> dict:
    return {
        "doc_code": doc["doc_code"], "source_kind": kind, "issuer": doc.get("issuer"),
        "recipients": None, "audience_status": "not_verified",
        "applicability_scope": None, "applicability_status": record.get("applicability_status", "not_verified"),
        "authority_limit": "Đối chiếu đúng văn bản, điều khoản và kỳ áp dụng.",
        "official_url": record.get("official_url") or doc["source_url"],
        "pdf_url": record.get("download_url"),
        "pdf_sha256": record.get("sha256"), "pdf_pages": record.get("total_pages"),
        "rights_status": record.get("rights_status", RIGHTS_PENDING),
        "issue_date": doc.get("issue_date"), "effective_date": doc.get("effective_date"),
        "expiry_date": doc.get("expiry_date"), "indexed": True,
    }


def _scrum75_ocr(raw: bytes, expected_hash: str, total: int) -> dict:
    source = json.loads(raw)
    if (source["sha256"] != expected_hash or source["total_pages"] != total
            or source["processed_pages"] != total
            or [p["page"] for p in source["pages"]] != list(range(1, total + 1))):
        raise ValueError(f"OCR mismatch for {source['file']}")
    return source


def _apply_scrum75(docs: dict, legal: dict, manifest: dict) -> tuple[dict, dict, list[dict]]:
    config = json.loads((SCRUM75 / "provenance.json").read_bytes())
    evidence = {name: _read_checked(SCRUM75 / name, digest) for name, digest in config["source_hashes"].items()}
    records = {row["evidence_id"]: row for row in csv.DictReader(
        evidence["scrum75_evidence_register_v1.csv"].decode("utf-8-sig").splitlines()
    )}
    law09 = json.loads(evidence["law09_signed_transcription.json"])
    # All top-level headings belong to the outer law on these signed-PDF pages.
    # Quoted headings, such as Article 70a of the Accounting Law, stay inline.
    law108_starts = [
        1, 1, 2, 2, 4, 5, 6, 7, 7, 8, 8, 9, 12, 13, 16, 17, 18, 21, 23, 24,
        25, 26, 29, 30, 31, 32, 34, 34, 35, 35, 36, 37, 38, 38, 39, 40, 40,
        43, 46, 51, 55, 56, 56, 56, 58, 60, 61, 61, 62, 63, 64, 64, 64,
    ]
    data = (
        (LAW_108, "Luật Quản lý thuế", "2025-12-10", "2026-07-01", "CON_HIEU_LUC",
         ["VAT", "PIT", "CIT"], law108_starts, "LUAT108_2025", "LAW108", 65),
        (LAW_149, "Luật sửa đổi, bổ sung một số điều của Luật Thuế giá trị gia tăng",
         "2025-12-11", "2026-01-01", "SUA_DOI_BO_SUNG", ["VAT"], [1, 2], "LUAT149_2025", "LAW149", 2),
        (LAW_09, "Luật sửa đổi, bổ sung một số điều của Luật Thuế thu nhập cá nhân, Luật Thuế giá trị gia tăng, Luật Thuế thu nhập doanh nghiệp và Luật Thuế tiêu thụ đặc biệt",
         "2026-04-24", "2026-04-24", "SUA_DOI_BO_SUNG", ["PIT", "VAT", "CIT"], [1, 1, 2, 2, 2], None, None, 2),
    )
    review_pages = {}
    for code, title, issued, effective, status, taxes, starts, key, evidence_id, total in data:
        if key:
            pdf = records[f"SCRUM75-{evidence_id}-PDF"]
            filename = f"scrum75_ocr_v1/{key}/{key}.json"
            ocr = _scrum75_ocr(evidence[filename], pdf["sha256"], total)
            pages = [p["text"].strip() for p in ocr["pages"]]
            if any(not page for page in pages):
                raise ValueError(f"Empty OCR text in {code}")
            review_pages[code] = ocr["pages_need_review"]
            if code == LAW_149:
                # The signed PDF names Law 90/2025, and the stray initial
                # characters on p. 2 overlap the official stamp.
                pages[0] = pages[0].replace("90/2023/QH15", "90/2025/QH15")
                pages[1] = pages[1][pages[1].index("Điều 2."):]
            method = "signed_pdf_ocr"
        else:
            filename = "law09_signed_transcription.json"
            pdf = {"source_record": law09["official_url"], "source_pdf": law09["pdf_url"],
                   "sha256": law09["pdf_sha256"]}
            pages = law09["pages"]
            method = "signed_pdf_manual_transcription"
        if len(pages) != total:
            raise ValueError(f"Unexpected page count in {code}")
        preamble, chunks, ranges = _law_sections(pages, starts, code)
        ids = build_stable_chunk_ids(code, chunks)
        shared = {"source_url": pdf["source_pdf"], "effective_date": effective, "expiry_date": None,
                  "status": status, "version": "signed-pdf-v2.3", "tax_types": taxes}
        for stable_id, chunk in zip(ids, chunks, strict=True):
            chunk.update(shared, stable_id=stable_id)
            article = chunk["article_number"]
            if (code == LAW_09 and article in {"1", "2", "3"}) or (code == LAW_108 and article == "13"):
                chunk["effective_date"] = "2026-01-01"
        docs[code] = {
            **shared, "doc_code": code, "doc_type": "LUAT", "hierarchy_level": 1, "issuer": "Quốc hội",
            "title": title, "issue_date": issued, "total_pages": total, "preamble": preamble,
            "source_file": f"supplemental_sources/scrum75/{filename}",
            "ocr_quality_status": "NEEDS_REVIEW" if key else "VERIFIED",
            "expert_review_status": "PENDING", "chunks": chunks,
        }
        manifest[code] = {"official_url": pdf["source_record"], "download_url": pdf["source_pdf"],
                          "sha256": pdf["sha256"], "total_pages": total,
                          "applicability_status": "signed_pdf_scope_recorded"}
        legal[code] = {"source_review": {
            "pdf_url": pdf["source_pdf"], "pdf_sha256": pdf["sha256"], "pagination_source": method,
            "verified_chunk_pages": 0 if key else len(chunks),
            "automatically_mapped_pages": len(chunks) if key else 0, "unverified_chunk_pages": 0,
            "page_ranges": {key: ranges[i] for i, key in enumerate(ids)},
        }}
        if key:
            legal[code]["source_review"]["source_commit"] = config["source_commit"]

    legal[LAW_108]["effective_date_exceptions"] = [{
        "effective_date": "2026-01-01", "source_provision": "Khoản 2 Điều 52",
        "target_scope": "Điều 13 và việc dùng hóa đơn điện tử của hộ/cá nhân kinh doanh tại Điều 26",
    }]
    legal[LAW_108]["legal_relations"] = [{
        "source_doc_code": LAW_108, "target_doc_code": "38/2019/QH14", "type": "THAY_THE",
        "source_provision": "Khoản 3 Điều 52 và Điều 53",
        "target_scope": "Hết hiệu lực chung từ 01/07/2026, trừ khoản 1 và 3 Điều 53; riêng Điều 51 hết hiệu lực từ 01/01/2026",
        "effective_date": "2026-07-01", "source_url": manifest[LAW_108]["official_url"],
    }]
    legal[LAW_09]["effective_date_exceptions"] = [{
        "effective_date": "2026-01-01", "source_provision": "Khoản 2 Điều 5",
        "target_scope": "Điều 1, 2 và 3. Các mốc thuế suất tại Điều 4 được ghi trong biểu thuế.",
    }]
    for target, source, article, scope in [
        (TAX_LAW, LAW_149, 1, "Khoản 1, 25 Điều 5; khoản 5 Điều 9; bãi bỏ khoản 3 Điều 12 và điểm c khoản 9 Điều 15"),
        (TAX_LAW, LAW_09, 2, "Khoản 25 Điều 5"),
        ("109/2025/QH15", LAW_09, 1, "Khoản 1 Điều 7 về cá nhân cư trú sản xuất, kinh doanh"),
        ("67/2025/QH15", LAW_09, 3, "Bổ sung khoản 14a Điều 4"),
    ]:
        relation = next(r for r in legal[target]["legal_relations"] if r["source_doc_code"] == source)
        relation.update(target_scope=scope, source_stable_id=f"{source}::D{article}::K0::P0")
    legal[LAW_09]["legal_relations"] = [{
        "source_doc_code": LAW_09, "target_doc_code": "66/2025/QH15", "type": "SUA_DOI_BO_SUNG",
        "source_provision": "Điều 4 và khoản 1 Điều 5", "target_scope": "Điểm g mục 4 phần I biểu thuế tại khoản 1 Điều 8",
        "effective_date": "2026-04-24", "source_url": law09["official_url"],
        "source_stable_id": f"{LAW_09}::D4::K0::P0",
    }]
    vbhn_pdf = records["SCRUM75-VBHN112-PDF"]
    vbhn = _scrum75_ocr(evidence["scrum75_ocr_v1/VBHN112_2026/VBHN112_2026.json"], vbhn_pdf["sha256"], 16)
    review_pages["112/VBHN-VPQH"] = vbhn["pages_need_review"]
    refs = [{
        "doc_code": "112/VBHN-VPQH", "source_kind": "consolidated_text", "issuer": "Văn phòng Quốc hội",
        "recipients": None, "audience_status": "public_reference",
        "applicability_scope": "Tra cứu Luật Thuế TNCN theo bản hợp nhất ký ngày 20/05/2026.",
        "applicability_status": "reference_scope_recorded",
        "authority_limit": "Tra hiệu lực theo Luật 109/2025/QH15 và Luật 09/2026/QH16 trên từng điều; kiểm tra bản hợp nhất mới hơn khi cần.",
        "component_doc_codes": ["109/2025/QH15", LAW_09],
        "official_url": vbhn_pdf["source_record"], "pdf_url": vbhn_pdf["source_pdf"],
        "pdf_sha256": vbhn_pdf["sha256"], "pdf_pages": vbhn["total_pages"],
        "issue_date": "2026-05-20", "effective_date": None, "expiry_date": None,
        "rights_status": RIGHTS_PENDING, "indexed": False, "source_commit": config["source_commit"],
    }]
    config["ocr_review_pages"] = review_pages
    return config, evidence, refs


def build_snapshot(base: Path) -> tuple[dict, dict, dict]:
    config = json.loads((HANDOFF / "integration_v2.3.json").read_bytes())
    checked = {name: _read_checked(HANDOFF / name, digest) for name, digest in config["source_hashes"].items()}
    snapshot = json.loads(_read_checked(base, config["base_sha256"]))
    summary = snapshot["summary"]
    if summary["snapshot_version"] != "v2.2" or summary["failed_documents"]:
        raise ValueError("Expected a valid v2.2 base snapshot")
    docs = {doc["doc_code"]: doc for doc in snapshot["documents"]}
    expected = {c["stable_id"]: code for code in (DECREE, CIRCULAR) for c in docs[code]["chunks"]
                if c["source_page"] is None}
    legal = snapshot["legal_metadata"]
    manifest = {row["legal_identifier"]: row for row in json.loads(checked["ocr_pilot_manifest.json"])}
    supplements = {row["doc_code"]: row for row in json.loads((SOURCE_DIR / "manifest.json").read_bytes())["sources"]}
    queue = list(csv.DictReader(checked["scrum66_review_queue_v1.csv"].decode("utf-8-sig").splitlines()))
    expected_review_pages = {
        (code, page): manifest[code]["sha256"]
        for code in (LAW, DECREE, CIRCULAR)
        for page in range(1, manifest[code]["total_pages"] + 1)
    }
    actual_review_pages = {
        (row["legal_identifier"], int(row["pdf_page"])): row["source_pdf_sha256"] for row in queue
    }
    if len(queue) != len(actual_review_pages) or actual_review_pages != expected_review_pages:
        raise ValueError("OCR review queue does not match the signed PDF manifest")
    issues = []

    for code in (DECREE, CIRCULAR):
        doc, record = docs[code], manifest[code]
        pages = _pdf_pages(json.loads(checked[f"{record['source_id']}.pages.json"]), record["total_pages"])
        overrides = {key: page for key, page in config["verified_page_overrides"].items() if key.startswith(code + "::")}
        mapping = _page_anchors(doc, pages, supplements[code], overrides)
        old_review = legal[code]["source_review"]
        doc.update(source_url=record["download_url"], total_pages=len(pages))
        for chunk in doc["chunks"]:
            matched = mapping.get(chunk["stable_id"])
            chunk.update(source_url=doc["source_url"], source_page=matched["page"] if matched else None)
        unresolved = [chunk["stable_id"] for chunk in doc["chunks"] if chunk["source_page"] is None]
        legal[code]["source_review"] = {
            "source_commit": config["source_commit"], "pdf_url": doc["source_url"],
            "pdf_sha256": record["sha256"], "text_source": old_review,
            "pagination_source": "signed_pdf_ocr", "verified_chunk_pages": len(overrides),
            "automatically_mapped_pages": len(mapping) - len(overrides),
            "unverified_chunk_pages": len(unresolved), "page_mapping": mapping,
        }
        if unresolved:
            issues.append({"doc_code": code, "issue_type": "UNMAPPED_SIGNED_PDF_PAGE",
                           "count": len(unresolved), "stable_ids": unresolved})

    record = manifest[LAW]
    pages = _pdf_pages(json.loads(checked[f"{record['source_id']}.pages.json"]), record["total_pages"])
    preamble, law_chunks, ranges = _law_sections(pages, config["law_article_start_pages"])
    law_shared = {"source_url": record["download_url"], "effective_date": "2025-07-01",
                  "expiry_date": None, "status": "SUA_DOI_BO_SUNG", "version": "signed-pdf-scrum66",
                  "tax_types": ["VAT"]}
    ids = build_stable_chunk_ids(LAW, law_chunks)
    for key, chunk in zip(ids, law_chunks, strict=True):
        chunk.update(law_shared, stable_id=key)
    docs[LAW] = {
        **law_shared, "doc_code": LAW, "doc_type": "LUAT", "hierarchy_level": 1, "issuer": "Quốc hội",
        "title": "Luật sửa đổi, bổ sung một số điều của Luật Đấu thầu, Luật Đầu tư theo phương thức đối tác công tư, Luật Hải quan, Luật Thuế giá trị gia tăng, Luật Thuế xuất khẩu, thuế nhập khẩu, Luật Đầu tư, Luật Đầu tư công, Luật Quản lý, sử dụng tài sản công",
        "issue_date": "2025-06-25", "total_pages": len(pages), "source_file": "LUAT90_2025.pages.json",
        "preamble": preamble, "ocr_quality_status": "NEEDS_REVIEW", "expert_review_status": "PENDING",
        "chunks": law_chunks,
    }
    legal[LAW] = {
        "source_review": {"source_commit": config["source_commit"], "pdf_url": record["download_url"],
                          "pdf_sha256": record["sha256"], "pagination_source": "signed_pdf_ocr",
                          "verified_chunk_pages": 1, "automatically_mapped_pages": len(ids) - 1,
                          "unverified_chunk_pages": 0,
                          "page_ranges": {key: ranges[i] for i, key in enumerate(ids)}},
        "scope": {"vat_amendment_article": "4", "other_articles": "Các lĩnh vực khác của Luật 90"},
    }
    q1 = next(item for item in legal[TAX_LAW]["supporting_sources"] if item["source_doc_code"] == LAW)
    q1.update(indexed=True, stable_id=f"{LAW}::D4::K0::P0", source_pdf_url=record["download_url"],
              source_page=32, source_page_end=33, pinpoint_pdf_page=33)
    scrum75, evidence, refs = _apply_scrum75(docs, legal, manifest)
    missing = list(csv.DictReader(evidence["scrum75_missing_source_page_queue_v1.csv"].decode("utf-8-sig").splitlines()))
    # Repair only the two known mojibake forms. The pinned base validates every ID.
    requested = {
        row["stable_id"].replace("NÄ\x90-CP::", "NĐ-CP::").replace("::PÄ‘", "::Pđ"): row["doc_code"]
        for row in missing
    }
    if len(missing) != len(requested) or requested != expected:
        raise ValueError("SCRUM-75 missing-page queue does not match v2.2")
    for code in (DECREE, CIRCULAR):
        source_review = legal[code]["source_review"]
        source_review["scrum75_queue_remaining"] = sum(
            key not in source_review["page_mapping"] for key in requested if requested[key] == code
        )
        for key, match in source_review["page_mapping"].items():
            match["listed_in_scrum75_queue"] = key in requested
    for code, review in legal.items():
        for relation in review.get("legal_relations", []):
            if code not in {relation["source_doc_code"], relation["target_doc_code"]}:
                raise ValueError(f"Legal relation filed under the wrong document: {code}")
            date.fromisoformat(relation["effective_date"])

    scopes = {
        LAW: "Luật sửa đổi nhiều lĩnh vực; Điều 4 là quy định về thuế GTGT dùng cho Q1.",
        DECREE: "Bản gốc của Nghị định 181; Điều 25–26 dùng để đối chiếu Q2 theo kỳ 08/2025.",
        CIRCULAR: "Bản gốc của Thông tư 69; Điều 6 và 10 phục vụ căn cứ và quan hệ hiệu lực trong Q2.",
        LAW_108: "Quản lý thuế. Điều 52–53 quy định ngoại lệ hiệu lực và chuyển tiếp.",
        LAW_149: "Sửa Điều 5, 9, 12 và 15 Luật Thuế GTGT. Đối chiếu quy định sửa đổi tiếp theo tại Luật 09.",
        LAW_09: "Sửa TNCN, GTGT, TNDN và TTĐB. Khoản 2 Điều 5 quy định ngoại lệ cho Điều 1–3.",
    }
    source_records = []
    for code, doc in docs.items():
        if not doc.get("issuer"):
            doc["issuer"] = ISSUERS.get(doc["doc_type"])
        row = _source_row(doc, manifest.get(code, {}), "normative_document")
        row["applicability_scope"] = scopes.get(code)
        if code in (LAW, DECREE, CIRCULAR, LAW_108, LAW_149):
            row["source_commit"] = config["source_commit"] if code in (LAW, DECREE, CIRCULAR) else scrum75["source_commit"]
        row["rights_scope"] = "official_legal_text_pending_enterprise_review"
        source_records.append(row)
    additions = json.loads((HANDOFF / "reference_metadata.json").read_bytes())
    qa = next(row for row in additions["references"] if row["source_kind"] == "official_qa")
    qa.update(issuer="Thuế thành phố Hà Nội", recipients=["Người hỏi về thuế TNCN từ tiền lương, tiền công"],
              audience_status="case_specific_public_qa", issue_date="2026-03-14",
              source_format="html", rights_scope="link_and_metadata_only_pending_reuse_review",
              archive_sha256=scrum75["qa_archive_sha256"],
              reported_sha256=next(row["sha256"] for row in csv.DictReader(
                  evidence["scrum75_evidence_register_v1.csv"].decode("utf-8-sig").splitlines()
              ) if row["evidence_id"] == "SCRUM75-QA-84703"),
              archive_status="hash_mismatch_with_handoff_register",
              source_commit=scrum75["source_commit"])
    source_records.extend([*additions["references"], *refs])
    register = {
        "snapshot_version": "v2.3",
        "source_commit": config["source_commit"],
        "scrum75_source_commit": scrum75["source_commit"],
        "required_sources_status": "additional_required_list_not_confirmed",
        "open_source_checks": [
            {"doc_code": code, "source_kind": "official_letter", "status": "official_record_not_confirmed"}
            for code in ("11675/BTC-TCT", "1429/TCT-CS", "4052/BTC-TCT")
        ],
        "ocr_review": {
            "file": "scrum66_review_queue_v1.csv",
            "source_pages": len(queue),
            "follow_up_flags": sum(row["needs_human_follow_up"] == "true" for row in queue),
            "scrum75_review_pages": scrum75["ocr_review_pages"],
            "scrum75_handoff_register": "scrum75_unverified_pages_v1.csv",
            "resolved_handoff_source_checks": {LAW_09: manifest[LAW_09]["official_url"]},
        },
        "source_kinds": additions["source_kinds"],
        "sources": source_records,
    }
    documents = list(docs.values())
    all_ids = Counter(c["stable_id"] for d in documents for c in d["chunks"])
    if any(count != 1 for count in all_ids.values()):
        raise ValueError("Duplicate stable_id in v2.3")
    version = {"snapshot_version": "v2.3", "created_at": scrum75["created_at"]}
    summary.update(**version, total_files=len(documents), ingested_documents=len(documents),
                   total_chunks=len(all_ids), total_segment_issues=len(issues),
                   base_snapshot_version="v2.2", base_normalized_sha256=config["base_sha256"],
                   input_files_by_format={"ocr_json": 13, "gazette_txt": 2, "signed_pdf_transcription": 1},
                   source_pdf_pages=sum(doc["total_pages"] for doc in documents),
                   ocr_follow_up_flags=register["ocr_review"]["follow_up_flags"],
                   scrum75_ocr_review_pages=sum(map(len, scrum75["ocr_review_pages"].values())),
                   scrum75_missing_page_queue={
                       "total": len(missing),
                       "unmapped": sum(legal[code]["source_review"]["scrum75_queue_remaining"] for code in (DECREE, CIRCULAR)),
                   })
    snapshot["documents"] = documents
    return snapshot, {**version, "failed_documents": [], "segment_issues": issues}, register


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=DEFAULT_OUTPUT / "snapshot_v2.2.json")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    snapshot, issues, register = build_snapshot(args.base)
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    files = {"snapshot_v2.3.json": snapshot, "issues_v2.3.json": issues, "source_register_v2.3.json": register}
    for filename, data in files.items():
        (output / filename).write_bytes(json.dumps(data, ensure_ascii=False, indent=2).encode() + b"\n")
    mapping_file = "page_mapping_v2.3.csv"
    with (output / mapping_file).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("doc_code", "stable_id", "citation_path", "source_page", "method",
                         "listed_in_scrum75_queue", "pdf_url", "pdf_sha256"))
        for doc in snapshot["documents"]:
            code = doc["doc_code"]
            if code not in (DECREE, CIRCULAR):
                continue
            review = snapshot["legal_metadata"][code]["source_review"]
            for chunk in doc["chunks"]:
                key = chunk["stable_id"]
                match = review["page_mapping"].get(key, {})
                writer.writerow((code, key, chunk["citation_path"], chunk["source_page"],
                                 match.get("method", "unmapped"), match.get("listed_in_scrum75_queue", False),
                                 review["pdf_url"], review["pdf_sha256"]))
    report = build_report(output / "snapshot_v2.3.json", output / "issues_v2.3.json", None, None)
    (output / "coverage_v2.3.md").write_bytes(report.encode())
    checksum_lines = [
        f"{hashlib.sha256((output / name).read_bytes()).hexdigest()}  {name}"
        for name in (*files, "coverage_v2.3.md", mapping_file)
    ]
    (output / "checksums_v2.3.txt").write_bytes(("\n".join(checksum_lines) + "\n").encode())
    print(json.dumps(snapshot["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
