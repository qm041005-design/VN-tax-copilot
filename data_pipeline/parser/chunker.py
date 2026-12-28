import re
from datetime import date, datetime
from typing import Any, Callable, Dict, List, Optional


def combine_context(*parts: Optional[str]) -> str:
    return " ".join(
        part.strip()
        for part in parts
        if part and part.strip()
    )


def _to_datetime(value: Any) -> Optional[datetime]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day)
    if isinstance(value, str) and value.strip():
        try:
            return datetime.fromisoformat(value.strip().replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            return None
    return None


def _has_raw_value(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str) and not value.strip():
        return False
    return True


def _resolve_status(meta: Dict[str, Any]) -> str:
    explicit_status = meta.get("legal_status") or meta.get("status")
    if explicit_status and str(explicit_status).strip():
        return str(explicit_status).strip()

    raw_eff = meta.get("effective_date")
    if not _has_raw_value(raw_eff):
        return "CHUA_XAC_DINH"

    eff_dt = _to_datetime(raw_eff)
    if eff_dt is None:
        return "CHUA_XAC_DINH"

    raw_as_of = meta.get("as_of")
    if _has_raw_value(raw_as_of):
        ref_dt = _to_datetime(raw_as_of)
        if ref_dt is None:
            return "CHUA_XAC_DINH"
    else:
        ref_dt = datetime.now()

    raw_exp = meta.get("expiry_date")
    exp_dt: Optional[datetime] = None
    if _has_raw_value(raw_exp):
        exp_dt = _to_datetime(raw_exp)
        if exp_dt is None:
            return "CHUA_XAC_DINH"

    if ref_dt < eff_dt:
        return "CHUA_XAC_DINH"

    if exp_dt is not None and ref_dt >= exp_dt:
        return "HET_HIEU_LUC"

    return "CON_HIEU_LUC"


def extract_preamble(text: str) -> str:
    """Trích xuất đoạn mở đầu / căn cứ pháp lý nằm trước Điều đầu tiên."""
    if not text or not text.strip():
        return ""
    first_art = re.search(
        r"^[ \t]*Điều[ \t]+\d+[a-zA-ZđĐ]?[ \t]*[.:]",
        text,
        re.MULTILINE | re.IGNORECASE,
    )
    if not first_art:
        return text.strip()
    return text[: first_art.start()].strip()


def _build_metadata_fields(
    metadata: Optional[Dict[str, Any]],
    source_page: Optional[int],
    hierarchy_level: int,
    preamble: str = "",
) -> Dict[str, Any]:
    meta = metadata or {}
    return {
        "source_page": source_page if source_page is not None else meta.get("source_page"),
        "source_url": meta.get("source_url"),
        "doc_type": meta.get("doc_type", "UNKNOWN"),
        "hierarchy_level": hierarchy_level,
        "effective_date": meta.get("effective_date"),
        "expiry_date": meta.get("expiry_date"),
        "status": _resolve_status(meta),
        "ocr_quality_status": meta.get("ocr_quality_status", "RAW"),
        "expert_review_status": meta.get("expert_review_status", "PENDING"),
        "version": meta.get("version", "1.0"),
        "amends_doc_code": meta.get("amends_doc_code"),
        "replaces_doc_code": meta.get("replaces_doc_code"),
        "preamble": preamble or meta.get("preamble", ""),
    }


_DIGITAL_SIG_BLOCK_RE = re.compile(
    r"^[ \t]*(?:Người ký|Ký bởi)[ \t]*:[^\n]*"
    r"(?:\n[ \t]*(?:Email|Cơ quan|Thời gian ký|Chức vụ|Đơn vị)[ \t]*:[^\n]*)*",
    re.MULTILINE | re.IGNORECASE,
)

_OCR_STAMP_NOTE_RE = re.compile(
    r"^[ \t]*\[(?:Ký bởi|Có dấu|Ghi chú dấu|Chữ ký)[^\]]*\][ \t]*$",
    re.MULTILINE | re.IGNORECASE,
)

_CONG_BAO_HEADER_RE = re.compile(
    r"^[ \t]*(?:\d{1,4}[ \t]+)?CÔNG BÁO[ \t]*/[ \t]*Số[^\n]*$",
    re.MULTILINE | re.IGNORECASE,
)

_STRAY_PAGE_NUM_RE = re.compile(
    r"^[ \t]*(?:(?:[-–—][ \t]*)?\d{1,4}(?:[ \t]*[-–—])?|Trang[ \t]+\d{1,4}(?:[ \t]*/[ \t]*\d{1,4})?)[ \t]*$",
    re.MULTILINE | re.IGNORECASE,
)

_DOC_FOOTER_RE = re.compile(
    r"^[ \t]*(?:"
    r"(?:Nơi nhận|NƠI NHẬN)[ \t]*:"
    r"|Luật này (?:đã )?được Quốc hội\b"
    r"|Pháp lệnh này (?:đã )?được Ủy ban Thường vụ Quốc hội\b"
    r"|Nghị quyết này (?:đã )?được Quốc hội\b"
    r"|(?:TM\.[ \t]*CHÍNH PHỦ|KT\.[ \t]*(?:THỦ TƯỚNG|BỘ TRƯỞNG|TỔNG CỤC TRƯỞNG)|TL\.[ \t]*BỘ TRƯỞNG|CHỦ TỊCH QUỐC HỘI|THỦ TƯỚNG|BỘ TRƯỞNG)[ \t]*$"
    r")",
    re.MULTILINE,
)


def clean_ocr_noise(text: str) -> str:
    """Loại bỏ rác OCR: ký tự BOM, khối chữ ký số, dấu tiếp nhận, số trang đứng lẻ."""
    if not text:
        return ""
    cleaned = text.replace("\ufeff", "")
    cleaned = _DIGITAL_SIG_BLOCK_RE.sub("", cleaned)
    cleaned = _OCR_STAMP_NOTE_RE.sub("", cleaned)
    cleaned = _CONG_BAO_HEADER_RE.sub("", cleaned)
    cleaned = _STRAY_PAGE_NUM_RE.sub("", cleaned)
    cleaned = re.sub(r"\n[ \t]*\n(?:[ \t]*\n)+", "\n\n", cleaned)
    return cleaned.strip()


def _strip_trailing_doc_footer(art_body_raw: str) -> str:
    """Cắt bỏ phần thông qua Luật, Nơi nhận và khối ký tên ở cuối văn bản."""
    match = _DOC_FOOTER_RE.search(art_body_raw)
    if match:
        return art_body_raw[: match.start()]
    return art_body_raw


_SECTION_LINE_RE = re.compile(
    r"^[ \t]*(?i:chương|mục)[ \t]+(?:[IVXLCDM]+|\d+)([ \t]*[.:–-])?[ \t]*([^\n]*)$",
    re.MULTILINE,
)


def _is_heading_title_text(text: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return True
    letters = [ch for ch in stripped if ch.isalpha()]
    if not letters:
        return True
    return (sum(1 for ch in letters if ch.isupper()) / len(letters)) >= 0.7


def _strip_trailing_section_headings(art_body_raw: str) -> str:
    """Cắt bỏ tiêu đề Chương/Mục tiếp theo bị dính ở cuối nội dung Điều."""
    for match in _SECTION_LINE_RE.finditer(art_body_raw):
        has_delim = match.group(1) is not None
        same_line_rest = (match.group(2) or "").strip()
        if same_line_rest:
            if has_delim:
                if not same_line_rest[0].isupper():
                    continue
            elif not _is_heading_title_text(same_line_rest):
                continue
        tail_after_line = art_body_raw[match.end():].strip()
        if tail_after_line and tail_after_line[0].islower():
            continue
        return art_body_raw[: match.start()]
    return art_body_raw


def _find_unquoted_matches(pattern: Any, text: str) -> List[Any]:
    quote_pairs = {"“": "”", "«": "»"}
    stack: List[tuple[str, int]] = []
    quoted_ranges: List[tuple[int, int]] = []

    for index, character in enumerate(text):
        if stack and character == stack[-1][0]:
            _, start = stack.pop()
            quoted_ranges.append((start, index + 1))
        elif character in quote_pairs:
            stack.append((quote_pairs[character], index))

    if not quoted_ranges:
        return list(pattern.finditer(text))

    quoted_ranges.sort()
    matches = []
    range_index = 0
    for match in pattern.finditer(text):
        position = match.start()
        while range_index < len(quoted_ranges) and quoted_ranges[range_index][1] <= position:
            range_index += 1
        if range_index == len(quoted_ranges) or position < quoted_ranges[range_index][0]:
            matches.append(match)
    return matches


def _previous_nonempty_line(text: str, offset: int) -> str:
    line_end = offset
    while line_end > 0:
        line_start = text.rfind("\n", 0, line_end) + 1
        line = text[line_start:line_end].strip()
        if line:
            return line
        line_end = line_start - 1
    return ""


def chunk_legal_document(
    text: str,
    doc_code: str,
    hierarchy_level: int = 5,
    source_page: Optional[int] = None,
    metadata: Optional[Dict[str, Any]] = None,
    _page_locator: Optional[Callable[[int], int]] = None,
) -> List[Dict[str, Any]]:
    chunks: List[Dict[str, Any]] = []

    if not text or not text.strip():
        return chunks

    preamble_text = extract_preamble(text)
    base_meta = _build_metadata_fields(
        metadata,
        source_page,
        hierarchy_level,
        preamble=preamble_text,
    )

    def _meta_for_offset(offset: int) -> Dict[str, Any]:
        if _page_locator is None:
            return dict(base_meta)
        return {**base_meta, "source_page": _page_locator(offset)}

    article_pattern = re.compile(
        r"^[ \t]*['’]?Điều[ \t]+(\d+[a-zA-ZđĐ]?)[ \t]*[.:][ \t]*(.*)$",
        re.MULTILINE | re.IGNORECASE,
    )

    articles = []
    for match in article_pattern.finditer(text):
        if _previous_nonempty_line(text, match.start()) in {"“", "«"}:
            continue
        articles.append(match)
    if not articles:
        return chunks

    clause_pattern = re.compile(
        r"^[ \t]*(\d+[a-zA-ZđĐ]?)\.[ \t]+(.*)$",
        re.MULTILINE,
    )

    point_pattern = re.compile(
        r"^[ \t]*([a-zđ])\)[ \t]*(.*)$",
        re.MULTILINE | re.IGNORECASE,
    )

    for i, art_match in enumerate(articles):
        art_num = art_match.group(1).strip().lower()
        art_title = art_match.group(2).strip()

        body_start = art_match.end()
        body_end = articles[i + 1].start() if i + 1 < len(articles) else len(text)
        art_body_raw = _strip_trailing_doc_footer(
            _strip_trailing_section_headings(text[body_start:body_end])
        )
        art_body = clean_ocr_noise(art_body_raw)

        if not art_body:
            continue

        clause_matches = _find_unquoted_matches(clause_pattern, art_body_raw)

        if clause_matches:
            art_intro = clean_ocr_noise(art_body_raw[: clause_matches[0].start()])

            for clause_index, cl_match in enumerate(clause_matches):
                cl_num = cl_match.group(1).strip().lower()
                cl_end = (
                    clause_matches[clause_index + 1].start()
                    if clause_index + 1 < len(clause_matches)
                    else len(art_body_raw)
                )
                cl_raw = art_body_raw[cl_match.start(2) : cl_end]
                cl_content = clean_ocr_noise(cl_raw)
                cl_abs_start = body_start + cl_match.start()
                cl_content_abs_start = body_start + cl_match.start(2)

                point_matches = _find_unquoted_matches(point_pattern, cl_raw)

                if point_matches:
                    clause_intro = clean_ocr_noise(cl_raw[: point_matches[0].start()])

                    for point_index, pt_match in enumerate(point_matches):
                        pt_letter = pt_match.group(1).lower()
                        point_end = (
                            point_matches[point_index + 1].start()
                            if point_index + 1 < len(point_matches)
                            else len(cl_raw)
                        )
                        pt_content = clean_ocr_noise(cl_raw[pt_match.start(2) : point_end])
                        pt_abs_start = cl_content_abs_start + pt_match.start()

                        citation = (
                            f"Điểm {pt_letter}, "
                            f"Khoản {cl_num}, "
                            f"Điều {art_num}, "
                            f"{doc_code}"
                        )
                        full_text = combine_context(
                            art_intro,
                            clause_intro,
                            pt_content,
                        )

                        chunks.append(
                            {
                                "article_number": art_num,
                                "article_title": art_title,
                                "article_intro": art_intro,
                                "clause_number": cl_num,
                                "clause_intro": clause_intro,
                                "point_letter": pt_letter,
                                "citation_path": citation,
                                "content": f"{citation}: {full_text}",
                                **_meta_for_offset(pt_abs_start),
                            }
                        )
                else:
                    citation = f"Khoản {cl_num}, Điều {art_num}, {doc_code}"
                    full_text = combine_context(art_intro, cl_content)

                    chunks.append(
                        {
                            "article_number": art_num,
                            "article_title": art_title,
                            "article_intro": art_intro,
                            "clause_number": cl_num,
                            "clause_intro": "",
                            "point_letter": "",
                            "citation_path": citation,
                            "content": f"{citation}: {full_text}",
                            **_meta_for_offset(cl_abs_start),
                        }
                    )
        else:
            point_matches = _find_unquoted_matches(point_pattern, art_body_raw)

            if point_matches:
                art_intro = clean_ocr_noise(art_body_raw[: point_matches[0].start()])

                for point_index, pt_match in enumerate(point_matches):
                    pt_letter = pt_match.group(1).lower()
                    point_end = (
                        point_matches[point_index + 1].start()
                        if point_index + 1 < len(point_matches)
                        else len(art_body_raw)
                    )
                    pt_content = clean_ocr_noise(art_body_raw[pt_match.start(2) : point_end])
                    pt_abs_start = body_start + pt_match.start()

                    citation = f"Điểm {pt_letter}, Điều {art_num}, {doc_code}"
                    full_text = combine_context(art_intro, pt_content)

                    chunks.append(
                        {
                            "article_number": art_num,
                            "article_title": art_title,
                            "article_intro": art_intro,
                            "clause_number": "0",
                            "clause_intro": "",
                            "point_letter": pt_letter,
                            "citation_path": citation,
                            "content": f"{citation}: {full_text}",
                            **_meta_for_offset(pt_abs_start),
                        }
                    )
            else:
                citation = f"Điều {art_num}, {doc_code}"

                chunks.append(
                    {
                        "article_number": art_num,
                        "article_title": art_title,
                        "article_intro": art_body,
                        "clause_number": "0",
                        "clause_intro": "",
                        "point_letter": "",
                        "citation_path": citation,
                        "content": f"{citation}: {art_body}",
                        **_meta_for_offset(art_match.start()),
                    }
                )

    return chunks


def chunk_ocr_pages(
    pages: List[Dict[str, Any]],
    doc_code: str,
    hierarchy_level: int = 5,
    metadata: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """
    Parse verified OCR pages grouped into contiguous page runs to avoid
    cross-gap article bleeding and map exact source_page by match offset.
    """
    if not pages:
        return []

    sorted_pages = sorted(
        (item for item in pages if (item.get("text") or "").strip()),
        key=lambda p: int(p["page"]),
    )
    if not sorted_pages:
        return []

    page_groups: List[List[Dict[str, Any]]] = []
    for item in sorted_pages:
        page_num = int(item["page"])
        if not page_groups or page_num - int(page_groups[-1][-1]["page"]) > 1:
            page_groups.append([item])
        else:
            page_groups[-1].append(item)

    first_group_text = "\n".join((item.get("text") or "").strip() for item in page_groups[0])
    doc_preamble = (metadata or {}).get("preamble") or extract_preamble(first_group_text)

    all_chunks: List[Dict[str, Any]] = []
    for group in page_groups:
        full_parts: List[str] = []
        page_ranges: List[tuple[int, int, int]] = []
        cursor = 0

        for item in group:
            page_num = int(item["page"])
            page_text = clean_ocr_noise(item.get("text") or "")
            if full_parts:
                full_parts.append("\n")
                cursor += 1
            start_idx = cursor
            full_parts.append(page_text)
            cursor += len(page_text)
            page_ranges.append((start_idx, cursor, page_num))

        combined_text = "".join(full_parts)

        def _find_page_for_offset(offset: int, ranges=page_ranges) -> int:
            for start_i, end_i, p_num in ranges:
                if start_i <= offset < end_i:
                    return p_num
            for start_i, _, p_num in ranges:
                if offset < start_i:
                    return p_num
            return ranges[-1][2]

        group_chunks = chunk_legal_document(
            text=combined_text,
            doc_code=doc_code,
            hierarchy_level=hierarchy_level,
            source_page=page_ranges[0][2],
            metadata=metadata,
            _page_locator=_find_page_for_offset,
        )
        if doc_preamble:
            for ch in group_chunks:
                ch["preamble"] = doc_preamble
        all_chunks.extend(group_chunks)

    return all_chunks
