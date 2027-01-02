"""SCRUM-68/65: công cụ so sánh token thực giữa các chế độ lấy đoạn (top-k / adaptive)."""
import json
import math
from datetime import datetime
from pathlib import Path

import httpx
import pytest

from ai_engine.guardrails.llm_assessor import PROMPT
from ai_engine.providers import chat_json
from ai_engine.synthesis.backend_adapter import make_guarded_generator
from app.api.v1 import research as route
from app.core.database import SessionLocal
from app.models import LegalChunk, LegalDocument
from scripts import compare_retrieval_modes as compare
from tests.helpers import auth

AUTH = auth("alice", "thtax")
KEY = "secret-test-token-only"
CASES = [{"id": "C1", "question": "Thuế suất hàng hóa mẫu theo Luật 99/2099/QH99 là bao nhiêu?", "tax_period": "2099"},
         {"id": "C2", "question": "Hạn nộp hồ sơ khai thuế hàng hóa mẫu theo Luật 99/2099/QH99 là ngày nào?", "tax_period": "2099"}]


@pytest.fixture()
def provider(client, monkeypatch):
    for key, value in {"RESEARCH_AI_ENABLED": "true", "RESEARCH_AI_URL": "https://provider.example.test/v1/chat/completions",
                       "RESEARCH_AI_MODEL": "test-model", "RESEARCH_AI_API_KEY": KEY, "RESEARCH_AI_MAX_RETRIES": "0"}.items():
        monkeypatch.setenv(key, value)
    with SessionLocal() as db:
        doc = LegalDocument(doc_code="TEST/2099", title="Nguồn giả lập", effective_date=datetime(2099, 1, 1))
        db.add(doc)
        db.flush()
        for n in range(1, 13):
            db.add(LegalChunk(doc_id=doc.id, article_number=str(n), clause_number="0",
                              content="Thuế suất hàng hóa mẫu và hạn nộp hồ sơ khai thuế theo quy định giả lập số %d" % n,
                              citation_path="Điều %d TEST/2099" % n, effective_date=datetime(2099, 1, 1),
                              status="CON_HIEU_LUC", version="fixture-only"))
        db.commit()

    def handler(request):
        body = json.loads(request.content)
        passages = json.loads(body["messages"][-1]["content"]).get("passages", [])
        ids = [p["passage_id"] for p in passages]
        if body["messages"][0]["content"] == PROMPT:
            value = {"context_complete": True, "query_supported": True, "conflicts_resolved": True,
                     "assessments": [{"passage_id": i, "sufficient": i == ids[0], "reason_code": "sufficient" if i == ids[0] else "irrelevant"} for i in ids]}
        else:
            sections = {k: [] for k in ("issue", "facts", "authority", "analysis", "limitations", "next_steps")}
            for key in ("authority", "analysis"):
                sections[key] = [{"text": "Nội dung giả lập", "citation_ids": ids}]
            value = {"status": "draft", "sections": sections, "warnings": [], "clarification_questions": []}
        content = json.dumps(value, ensure_ascii=False)
        prompt, completion = math.ceil(len(request.content) / 4), math.ceil(len(content) / 4)
        return httpx.Response(200, json={"model": "test-model-v1", "usage": {"prompt_tokens": prompt, "completion_tokens": completion,
                              "total_tokens": prompt + completion}, "choices": [{"finish_reason": "stop", "message": {"content": content}}]})
    original = httpx.Client

    def local_client(**kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return original(**kwargs)
    monkeypatch.setattr(chat_json.httpx, "Client", local_client)
    monkeypatch.setattr(route, "_ASSESS", route._load("ai_engine.guardrails.llm_assessor:assess"))
    monkeypatch.setattr(route, "_GENERATE", make_guarded_generator(route._load("ai_engine.providers.chat_json:complete")))


def run(client, modes=None, **kw):
    return compare.run_comparison(client, AUTH, SessionLocal, CASES, modes or {"top3": 3, "top10": 10}, **kw)


def test_rows_report_real_stage_tokens(client, provider):
    rows = run(client)
    assert len(rows) == 4 and not any(r["error"] for r in rows)
    by = {(r["case_id"], r["mode"]): r for r in rows}
    for case in ("C1", "C2"):
        small, large = by[(case, "top3")], by[(case, "top10")]
        assert (small["passages_retrieved"], large["passages_retrieved"]) == (3, 10)
        assert (small["passages_sufficient"], large["passages_sufficient"]) == (1, 1)
        assert small["stage1_prompt"] < large["stage1_prompt"]
        assert abs(small["stage2_prompt"] - large["stage2_prompt"]) / large["stage2_prompt"] < 0.1   # bước 2 chỉ nhận đoạn đủ căn cứ
        assert large["combined_prompt"] == large["stage1_prompt"] + large["stage2_prompt"]
        assert large["status"] == "draft" and large["calls"] == 2 and large["cited"]


def test_summary_savings_and_agreement(client, provider):
    summary = compare.summarize(run(client), baseline="top10", candidate="top3")
    assert summary["paired_cases"] == 2 and summary["status_agreement"] == 2 and summary["cases_with_evidence_lost"] == 0
    assert summary["stage1_prompt"]["saving_pct"] > summary["combined_prompt"]["saving_pct"] > 0
    assert summary["stage1_prompt"]["top3"] < summary["stage1_prompt"]["top10"]


def test_evidence_loss_is_flagged():
    a = {"case_id": "X", "mode": "adaptive", "error": False, "status": "draft", "cited": ["1"], "stage1_prompt": 50, "combined_prompt": 80,
         "total_tokens": 90, "provider_ms": 5, "passages_retrieved": 5, "calls": 2}
    b = {**a, "mode": "top10", "cited": ["1", "2"], "stage1_prompt": 100, "combined_prompt": 130, "total_tokens": 150, "passages_retrieved": 10}
    summary = compare.summarize([a, b])
    assert summary["cases_with_evidence_lost"] == 1 and summary["per_case"][0]["evidence_lost"] == ["2"]
    assert summary["stage1_prompt"]["saving_pct"] == 50.0


def test_reference_comparison_with_thanh_numbers(client, provider):
    rows = run(client, {"top10": 10})
    r = rows[0]
    reference = {"live_gpt_sample_3_cases": {"runs": [
        {"case_id": "C1", "mode": "top10", "stage1_assessor": {"prompt_tokens": r["stage1_prompt"]},
         "stage2_synthesis": {"prompt_tokens": r["stage2_prompt"] * 2}, "combined_prompt_tokens": r["combined_prompt"]},
        {"case_id": "NOT-MEASURED", "mode": "top10"}]}}
    out = compare.compare_with_reference(rows, reference)
    assert len(out) == 1
    assert out[0]["stage1_prompt"]["diff_pct"] == 0.0
    assert out[0]["stage2_prompt"]["diff_pct"] == -50.0
    assert "Đối chiếu với số liệu của Thanh" in compare.render(rows, compare.summarize(rows, "top10", "top10"), out)


def test_unconfigured_model_is_reported_not_hidden(client):
    rows = run(client)                                   # không có fixture provider: không gọi model
    summary = compare.summarize(rows, baseline="top10", candidate="top3")
    assert summary["rows_without_model_calls"] == 4 and summary["stage1_prompt"]["saving_pct"] is None
    assert "KHÔNG gọi model lần nào: 4" in compare.render(rows, summary, [])


def test_budget_and_http_errors(client, provider):
    with pytest.raises(compare.BudgetExceeded):
        run(client, max_requests=3)
    rows = run(client, {"bad": 0})           # limit=0 bị API từ chối: ghi nhận lỗi, không làm sập cả lượt chạy
    assert all(r["error"] and r["http_status"] == 422 for r in rows)
    assert compare.summarize(rows, "bad", "bad")["paired_cases"] == 0


def test_output_has_no_secret_and_helpers(client, provider):
    rows = run(client)
    text = json.dumps(rows, ensure_ascii=False) + compare.render(rows, compare.summarize(rows, "top10", "top3"), [])
    assert KEY not in text and "Bearer" not in text
    assert compare.saving(50, 100) == 50.0 and compare.saving(10, 0) is None
    assert compare.stage_numbers([{"stage": "assessor", "prompt_tokens": 7, "completion_tokens": 3, "total_tokens": 10, "cached_tokens": 2}]
                                 )["assessor"] == {"calls": 1, "prompt_tokens": 7, "completion_tokens": 3, "cached_tokens": 2, "duration_ms": 0}


def test_cli_guards(tmp_path, monkeypatch):
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps(CASES), encoding="utf-8")
    monkeypatch.delenv("COMPARE_BEARER_TOKEN", raising=False)
    with pytest.raises(SystemExit):
        compare.main(["--cases", str(cases), "--output", str(tmp_path / "r.json")])        # thiếu token
    monkeypatch.setenv("COMPARE_BEARER_TOKEN", "x")
    (tmp_path / "exists.json").write_text("{}")
    with pytest.raises(SystemExit):
        compare.main(["--cases", str(cases), "--output", str(tmp_path / "exists.json")])    # không ghi đè
    with pytest.raises(SystemExit):
        compare.main(["--cases", str(cases), "--output", str(tmp_path / "n.json"), "--modes", "top99"])
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps([{"id": "x"}]), encoding="utf-8")
    with pytest.raises(ValueError):
        compare.load_cases(bad)
    assert [c["id"] for c in compare.load_cases(cases)] == ["C1", "C2"] and Path(compare.__file__).exists()
