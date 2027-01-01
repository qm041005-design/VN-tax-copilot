"""
app/api/v1/research.py  –  TRA CỨU TRONG HỒ SƠ: tìm nguồn luật + lưu lịch sử
==========================================================================
    POST /api/v1/research   body ResearchRequest -> 201 ResearchResponse

Luồng: kiểm tra quyền ghi hồ sơ -> tìm đoạn luật -> lưu 1 dòng research_history (citations = nguồn tìm được)
-> trả cả bản ghi lịch sử lẫn danh sách nguồn.
AI: research_callbacks() trả (assess, generate) theo cấu hình server; chưa cấu hình -> answer = null.
Không tìm thấy nguồn -> từ chối trả lời (abstention), ghi cảnh báo.
"""
import importlib
import hashlib

from ai_engine.providers.audit import audit_scope, summarize_events
from ai_engine.guardrails.llm_assessor import PROMPT as ASSESSOR_PROMPT
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.matters import _get_writable_or_error
from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.schemas.matter import HistoryCreate, HistoryOut
from app.schemas.source import ResearchRequest, ResearchResponse
from app.services import matter_service, source_service
from app.services.guarded_research_service import exception_notes, research_from_rows, unresolved_sources
from ai_engine.guardrails import redact_text, to_contract
from ai_engine.synthesis.backend_adapter import make_guarded_generator
from ai_engine.synthesis.prompt_templates import PROMPT_VERSION
from app.core.request_context import current_request_id
from app.core.config import settings


def _load(path: str):
    """"module:hàm" -> hàm. Sai đường dẫn -> lỗi ngay khi khởi động, không âm thầm tắt AI."""
    if not path:
        return None
    module, _, name = path.partition(":")
    return getattr(importlib.import_module(module), name)


_ASSESS = _load(settings.research_assessor)
_COMPLETE = _load(settings.research_completion)
_GENERATE = make_guarded_generator(_COMPLETE) if _COMPLETE else None


def research_callbacks():
    """Server-only injection point (RESEARCH_ASSESSOR / RESEARCH_COMPLETION trong .env).
    Không cấu hình -> (None, None): guardrails clarify/abstain, không gọi model.
    Generator luôn đi qua prompt + validator (make_guarded_generator), không gọi model trực tiếp."""
    return _ASSESS, _GENERATE

router = APIRouter(prefix="/research", tags=["Research (Tra cứu)"])

POLICY_VERSION = "SCRUM-32-v1"
NO_SOURCE = "Không tìm thấy căn cứ pháp lý phù hợp – hệ thống không đưa ra câu trả lời."


@router.post("", response_model=ResearchResponse, status_code=status.HTTP_201_CREATED,
             summary="Tra cứu trong hồ sơ và lưu vào lịch sử")
def research(data: ResearchRequest, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user),
             callbacks=Depends(research_callbacks)):
    matter = _get_writable_or_error(db, user, data.matter_id)
    quota = settings.research_quota_per_hour
    if quota and matter_service.research_count_last_hour(db, user) >= quota:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, f"Đã dùng hết {quota} lượt tra cứu trong 1 giờ, thử lại sau",
                            headers={"Retry-After": "600"})
    period = data.tax_period or matter.tax_period
    retrieval_query = " ".join(
        part.strip() for part in (data.question, data.material_facts) if part and part.strip()
    )
    try:
        rows = source_service.search(db, retrieval_query, data.doc_type, data.research_as_of, data.limit,
                                     tax_type=data.tax_type.value if data.tax_type else None, tax_period=period,
                                     facts=data.material_facts)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    hits = [source_service.to_hit(c) for c, _ in rows]
    assess, generate = callbacks
    with audit_scope() as provider_events:
        result = research_from_rows(data.question, rows, tax_period=period, material_facts=data.material_facts,
                                    assess=assess, generate=generate, scenario=data.clarification_scenario, case_facts=data.case_facts,
                                    as_of=data.research_as_of)
    warnings = ([] if hits else [NO_SOURCE]) + [f"{result.status}: {result.reason}"]
    warnings += [w for w in (result.message, *result.questions) if w]
    warnings.append("Nguồn tìm thấy chưa xác minh đầy đủ hiệu lực, chuyển tiếp và khả năng áp dụng.")
    if data.tax_type:
        warnings.append("Bộ lọc sắc thuế chỉ tìm văn bản đã được gán nhãn; nguồn chưa phân loại bị loại.")
    warnings += exception_notes(data.question, rows, tax_period=period, material_facts=data.material_facts)
    unresolved = unresolved_sources(rows, question=data.question, tax_period=period, material_facts=data.material_facts,
                                    as_of=data.research_as_of) if result.status != "draft" else []
    if unresolved:
        warnings.append(f"Chưa xác định được hiệu lực trong kỳ {period or 'tra cứu'} nên chưa đánh giá: "
                        + "; ".join(unresolved) + ". Thử chọn kỳ theo tháng/quý hoặc chuyển chuyên gia.")
    # Preserve candidate references in history for existing UI when no answer exists.
    # Once there is an answer, only keep its validated citation IDs.
    cited = [h for h in hits if h.source_id in result.citation_ids] if result.status == "draft" else hits
    contract = to_contract(result)
    history = matter_service.add_history(db, user, matter, HistoryCreate(
        question=redact_text(data.question).text, tax_type=data.tax_type,
        tax_period=redact_text(period).text if period else None,
        research_as_of=data.research_as_of.isoformat() if data.research_as_of else None,
        material_facts=redact_text(data.material_facts or "").text or None,
        clarification_scenario=data.clarification_scenario,
        case_facts={k: redact_text(v).text for k, v in data.case_facts.items()} or None, answer=result.answer,
        citations=[h.model_dump(include={"source_id", "title", "legal_identifier", "dieu", "khoan", "diem", "url"})
                   for h in cited],
        warnings=warnings, research_result=contract,
    ), provenance={"request_id": current_request_id.get(), "prompt_version": PROMPT_VERSION,
                    "policy_version": POLICY_VERSION, "retrieval_mode": settings.retrieval_mode,
                    "model": (settings.research_ai_model or None) if generate else None,
                    "source_snapshot": [f"{c.id}@{c.version}" for c, _ in rows]},
       guardrail_audit={"policy_version": POLICY_VERSION, "status": result.status, "reason": result.reason,
                       "assessment_records": list(result.assessment_records),
                       "generator_prompt_version": PROMPT_VERSION,
                       "assessor_prompt_sha256": hashlib.sha256(ASSESSOR_PROMPT.encode()).hexdigest(),
                       "provider_events": provider_events,
                       "provider_summary": summarize_events(provider_events)})
    return ResearchResponse(history=HistoryOut.model_validate(history), sources=hits,
                            research_result=contract)
