"""SCRUM-23 adapter: SQL search rows -> guarded AI pipeline.

Run backend with repository root on PYTHONPATH so ai_engine is importable.
Callbacks are injected by server code, never request-body fields.
"""
from datetime import date

from ai_engine.guardrails import ResearchContext, run_guarded_research
from app.models.legal_source import STATUS_ACTIVE, STATUS_UNKNOWN
from .legal_metadata import clause_label, date_status, effective_from, period_bounds, tax_year_exception


def _status(chunk, start, end, eff):
    """Trạng thái ghi sẵn (chuyên gia/registry) ưu tiên; không có thì tính từ ngày trong kỳ tra cứu.
    Đổi trạng thái giữa kỳ -> CHUA_XAC_DINH để guardrails chặn, không đoán."""
    doc = chunk.document
    stored = next((s for s in (getattr(chunk, "status", None), getattr(doc, "status", None))
                   if s and s != STATUS_UNKNOWN), None)
    if stored:
        return stored
    exp = getattr(chunk, "expiry_date", None) or getattr(doc, "expiry_date", None)
    first, last = date_status(eff, exp, start), date_status(eff, exp, end)
    return first if first == last else STATUS_UNKNOWN


def _bounds(tax_period, as_of):
    return period_bounds(tax_period) or (as_of or date.today(),) * 2


def _text(question, material_facts):
    return f"{question} {material_facts or ''}"


def exception_notes(question, rows, *, tax_period=None, material_facts=None):
    """Báo rõ khi dùng ngoại lệ kỳ áp dụng, để không nhầm với ngày hiệu lực chung của văn bản."""
    notes = {}
    for chunk, _ in rows:
        doc = chunk.document
        if doc.doc_code not in notes and (e := tax_year_exception(doc.applicability, _text(question, material_facts), tax_period)):
            general = f"có hiệu lực chung từ {doc.effective_date:%d/%m/%Y}, " if doc.effective_date else ""
            notes[doc.doc_code] = (f"{doc.doc_code} {general}áp dụng từ kỳ tính thuế năm {e.first_tax_year} "
                                   f"cho: {e.scope} ({e.source_provision}).")
    return list(notes.values())


def unresolved_sources(rows, *, question="", tax_period=None, material_facts=None, as_of=None):
    """Đoạn chưa chắc còn hiệu lực trong kỳ tra cứu: guardrails không đánh giá chúng (và chặn cả câu)."""
    start, end = _bounds(tax_period, as_of)
    return [chunk.citation_path or chunk.document.doc_code for chunk, _ in rows
            if _status(chunk, start, end, effective_from(chunk, _text(question, material_facts), tax_period)) != STATUS_ACTIVE]


def research_from_rows(question, rows, *, tax_period=None, material_facts=None,
                       assess=None, generate=None, scenario=None, case_facts=None, as_of=None):
    start, end = _bounds(tax_period, as_of)
    text = _text(question, material_facts)
    starts = {chunk.id: effective_from(chunk, text, tax_period) for chunk, _ in rows}
    passages = [
        {"passage_id": str(chunk.id), "legal_identifier": chunk.document.doc_code,
         "text": chunk.content,
         "dieu": getattr(chunk, "article_number", None),
         "khoan": clause_label(getattr(chunk, "clause_number", None)),
         "diem": getattr(chunk, "point_letter", None) or None,
         "doc_type": getattr(chunk.document, "doc_type", None),
         "effective_date": starts[chunk.id].isoformat() if getattr(chunk, "effective_date", None) else None,
         "expiry_date": (e.isoformat() if (e := getattr(chunk, "expiry_date", None) or getattr(chunk.document, "expiry_date", None)) else None),
         "version": getattr(chunk, "version", None),
         "status": _status(chunk, start, end, starts[chunk.id]),
         "document_effective_date": chunk.document.effective_date.isoformat() if getattr(chunk.document, "effective_date", None) else None,
         "document_version": getattr(chunk.document, "version", None),
         "source_page": getattr(chunk, "source_page", None)}
        for chunk, _score in rows
    ]
    return run_guarded_research(
        question, passages, ResearchContext(tax_period, material_facts, scenario=scenario, case_facts=case_facts),
        assess=assess, generate=generate,
    )
