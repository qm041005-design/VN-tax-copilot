"""SCRUM-54: audit lưu tổng hợp token/chi phí/thời gian, không lộ nội dung hay khóa."""
import json
from datetime import datetime

import httpx

from ai_engine.providers import chat_json
from ai_engine.synthesis.backend_adapter import make_guarded_generator
from app.api.v1 import research as route
from app.core.database import SessionLocal
from app.models import AuditLog, LegalChunk, LegalDocument
from tests.helpers import auth

AUTH = auth("alice", "thtax")
USAGE = {"prompt_tokens": 1000, "completion_tokens": 200, "total_tokens": 1200}


def test_audit_has_provider_summary(client, monkeypatch):
    for key, value in {"RESEARCH_AI_ENABLED": "true", "RESEARCH_AI_URL": "https://provider.example.test/chat/completions",
                       "RESEARCH_AI_MODEL": "test-model", "RESEARCH_AI_API_KEY": "secret-test-token-only",
                       "RESEARCH_AI_PRICE_INPUT_PER_1M": "1", "RESEARCH_AI_PRICE_OUTPUT_PER_1M": "2",
                       "RESEARCH_AI_PRICE_CURRENCY": "USD"}.items():
        monkeypatch.setenv(key, value)
    mid = client.post("/api/v1/matters", headers=AUTH, json={"title": "Fixture", "client_name": "Fixture", "tax_period": "2099"}).json()["id"]
    with SessionLocal() as db:
        doc = LegalDocument(doc_code="TEST/2099", title="Nguồn giả lập", effective_date=datetime(2099, 1, 1))
        db.add(doc)
        db.flush()
        chunk = LegalChunk(doc_id=doc.id, article_number="1", clause_number="0", content="Nguồn thuế giả lập",
                           citation_path="Điều 1 TEST/2099", effective_date=datetime(2099, 1, 1),
                           status="CON_HIEU_LUC", version="fixture-only")
        db.add(chunk)
        db.commit()
        pid = str(chunk.id)
    calls = []

    def handler(request):
        calls.append(1)
        if len(calls) == 1:
            result = {"context_complete": True, "query_supported": True, "conflicts_resolved": True,
                      "assessments": [{"passage_id": pid, "sufficient": True, "reason_code": "sufficient"}]}
        else:
            sections = {k: [] for k in ("issue", "facts", "authority", "analysis", "limitations", "next_steps")}
            for key in ("authority", "analysis"):
                sections[key] = [{"text": "Nội dung giả lập", "citation_ids": [pid]}]
            result = {"status": "draft", "sections": sections, "warnings": [], "clarification_questions": []}
        return httpx.Response(200, json={"model": "test-model-v1", "usage": USAGE,
                                         "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(result)}}]})
    original_client = httpx.Client

    def local_client(**kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return original_client(**kwargs)
    monkeypatch.setattr(chat_json.httpx, "Client", local_client)
    monkeypatch.setattr(route, "_ASSESS", route._load("ai_engine.guardrails.llm_assessor:assess"))
    monkeypatch.setattr(route, "_GENERATE", make_guarded_generator(route._load("ai_engine.providers.chat_json:complete")))

    r = client.post("/api/v1/research", headers=AUTH, json={"matter_id": mid, "question": "Nguồn thuế", "material_facts": "Giả lập"})
    assert r.status_code == 201, r.text
    assert r.json()["research_result"]["status"] == "draft"
    with SessionLocal() as db:
        audit = db.query(AuditLog).filter_by(action="research.guardrail", resource_id=r.json()["history"]["id"]).one()
    summary = audit.detail["provider_summary"]
    assert (summary["calls"], summary["failed_calls"], summary["retries"]) == (2, 0, 0)
    assert (summary["prompt_tokens"], summary["completion_tokens"], summary["total_tokens"]) == (2000, 400, 2400)
    assert summary["estimated_cost"] == 0.0028 and summary["cost_currency"] == "USD"
    assert summary["duration_ms"] >= 0
    stages = [e["stage"] for e in audit.detail["provider_events"]]
    assert stages == ["assessor", "generator"]
    assert audit.detail["provider_events"][0]["endpoint_host"] == "provider.example.test"
    assert "secret-test-token-only" not in repr(audit.detail)
