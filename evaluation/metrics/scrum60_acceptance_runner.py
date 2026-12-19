
"""
SCRUM-60 - Independent acceptance runner.

30 proposed questions.
Offline API testing with snapshot v2.1-scrum58.
No pytest fixtures and no real AI calls.
"""

import csv
import json
import os
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)

# Isolated acceptance environment
os.environ["DATABASE_URL"] = "sqlite:///./scrum60_ai_acceptance.db"
os.environ["APP_ENV"] = "dev"
os.environ["RESEARCH_AI_ENABLED"] = "false"
os.environ["AUTH_TOKENS"] = (
    "test-token-carol-local:carol:thtax:researcher"
)

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.database import engine
from app.main import app

DATASET = ROOT / "evaluation/datasets/scrum60_acceptance_questions.json"
OUTPUT = ROOT / "evaluation/reports/scrum60"

PREFIX = "/api/v1"
HEADERS = {
    "Authorization": "Bearer test-token-carol-local"
}

TAX_TYPES = {"VAT", "CIT", "PIT"}


def normalize(value):
    return re.sub(r"\s+", "", str(value or "")).casefold()


def stable_id(source):
    doc = source.get("legal_identifier") or ""
    article = source.get("dieu") or "0"
    clause = source.get("khoan") or "0"
    point = source.get("diem") or "0"

    return f"{doc}::D{article}::K{clause}::P{point}"


def matches(expected, source):
    expected = normalize(expected)

    if "::" in expected:
        return expected == normalize(stable_id(source))

    return expected == normalize(
        source.get("legal_identifier")
    )


def request_evidence(response):
    return {
        "http_status": response.status_code,
        "request_id": response.headers.get("X-Request-ID"),
        "body": response.json(),
    }


def verify_environment():
    assert engine.url.get_backend_name() == "sqlite"
    assert engine.url.database == "./scrum60_ai_acceptance.db"

    with engine.connect() as db:
        docs = db.execute(
            text("SELECT COUNT(*) FROM legal_documents")
        ).scalar_one()

        chunks = db.execute(
            text("SELECT COUNT(*) FROM legal_chunks")
        ).scalar_one()

    assert docs == 10, f"Unexpected document count: {docs}"
    assert chunks == 1676, f"Unexpected chunk count: {chunks}"

    print("Database verification: PASS")
    print("Documents:", docs)
    print("Chunks:", chunks)


def run_case(client, question, run_id):
    qid = question["id"]
    category = question.get("category")
    period = question.get("tax_period")
    tax_type = category if category in TAX_TYPES else None

    result = {
        "id": qid,
        "question": question["question"],
        "category": category,
        "tax_period": period,
        "expected_sources": question.get("expected_sources", []),
        "missing_sources": question.get("missing_sources", []),
        "expected_behavior": question.get("expected_behavior"),
        "expected_answer": question.get("expected_answer"),
        "acceptance_refs": question.get("acceptance_refs", []),
        "retrieval_status": "NOT_TESTED",
        "recall_at_10": None,
        "metadata_status": "NOT_TESTED",
        "history_status": "NOT_TESTED",
        "technical_status": "NOT_TESTED",
        "real_ai_status": "NOT_TESTED",
        "legal_review_status": "PENDING",
        "acceptance_status": "NOT_EVALUATED",
        "errors": [],
    }

    # 1. Search top 10 sources
    params = {
        "q": question["question"],
        "limit": 10,
    }

    if tax_type:
        params["tax_type"] = tax_type

    if period:
        params["tax_period"] = period

    start = time.perf_counter()

    search = client.get(
        f"{PREFIX}/sources/search",
        params=params,
        headers=HEADERS,
    )

    result["search_latency_ms"] = round(
        (time.perf_counter() - start) * 1000, 2
    )

    result["search_evidence"] = request_evidence(search)

    if search.status_code != 200:
        result["errors"].append("Source search failed")
        result["technical_status"] = "FAIL"
        return result

    sources = search.json()
    result["retrieved_count"] = len(sources)

    result["retrieved_sources"] = [
        {
            "rank": rank,
            "source_id": source.get("source_id"),
            "derived_stable_id": stable_id(source),
            "legal_identifier": source.get("legal_identifier"),
            "citation_path": source.get("citation_path"),
            "source_page": source.get("source_page"),
            "url": source.get("url"),
            "effective_date": source.get("effective_date"),
            "expiry_date": source.get("expiry_date"),
            "status": source.get("status"),
        }
        for rank, source in enumerate(sources, 1)
    ]

    expected = list(dict.fromkeys(result["expected_sources"]))

    found = [
        item for item in expected
        if any(matches(item, source) for source in sources)
    ]

    result["matched_sources"] = found
    result["unmatched_sources"] = [
        item for item in expected if item not in found
    ]

    # Only calculate exact Recall@10 for stable-ID labels.
    if expected and all("::" in item for item in expected):
        result["recall_at_10"] = round(
            len(found) / len(expected), 4
        )

        result["retrieval_status"] = (
            "PASS" if len(found) == len(expected)
            else "PARTIAL" if found
            else "MISS"
        )
    elif expected:
        result["retrieval_status"] = "MANUAL_REVIEW"
    else:
        result["retrieval_status"] = "NOT_APPLICABLE"

    # 2. Check citation metadata and source details
    metadata_issues = []
    detail_evidence = []

    for source in sources:
        sid = source.get("source_id")

        for field in (
            "source_id",
            "legal_identifier",
            "citation_path",
            "source_page",
            "url",
        ):
            if not source.get(field):
                metadata_issues.append(
                    f"{sid}: missing {field}"
                )

        if not sid:
            continue

        detail = client.get(
            f"{PREFIX}/sources/{sid}",
            headers=HEADERS,
        )

        detail_evidence.append({
            "source_id": sid,
            **request_evidence(detail),
        })

        if detail.status_code != 200:
            metadata_issues.append(
                f"{sid}: source detail unavailable"
            )
        elif not detail.json().get("content"):
            metadata_issues.append(
                f"{sid}: empty source content"
            )

    result["source_detail_evidence"] = detail_evidence
    result["metadata_issues"] = metadata_issues

    result["metadata_status"] = (
        "NOT_APPLICABLE" if not sources
        else "REVIEW_REQUIRED" if metadata_issues
        else "PASS"
    )

    # 3. Create an isolated matter for this question
    matter_payload = {
        "title": f"SCRUM-60 {run_id} {qid}",
        "client_name": "SCRUM-60 Synthetic Client",
        "description": "Independent offline acceptance test",
        "tax_types": [tax_type] if tax_type else [],
        "tax_period": period,
    }

    matter = client.post(
        f"{PREFIX}/matters",
        json=matter_payload,
        headers=HEADERS,
    )

    result["matter_evidence"] = request_evidence(matter)

    if matter.status_code != 201:
        result["errors"].append("Matter creation failed")
        result["technical_status"] = "FAIL"
        return result

    matter_id = matter.json()["id"]
    result["matter_id"] = matter_id

    # 4. Research request with real AI disabled
    payload = {
        "matter_id": matter_id,
        "question": question["question"],
        "material_facts": question.get("material_facts"),
        "limit": 10,
    }

    if tax_type:
        payload["tax_type"] = tax_type

    if period:
        payload["tax_period"] = period

    if question.get("case_facts"):
        payload["case_facts"] = question["case_facts"]

    if question.get("clarification_scenario"):
        payload["clarification_scenario"] = question[
            "clarification_scenario"
        ]

    start = time.perf_counter()

    research = client.post(
        f"{PREFIX}/research",
        json=payload,
        headers=HEADERS,
    )

    result["research_latency_ms"] = round(
        (time.perf_counter() - start) * 1000, 2
    )

    result["research_evidence"] = request_evidence(research)

    if research.status_code != 201:
        result["errors"].append("Research request failed")
        result["technical_status"] = "FAIL"
        return result

    response = research.json()
    history = response.get("history") or {}
    history_id = history.get("id")

    research_result = (
        response.get("research_result")
        or history.get("research_result")
        or {}
    )

    result["history_id"] = history_id
    result["offline_behavior"] = research_result.get("status")

    # 5. Verify that research was saved to history
    saved = client.get(
        f"{PREFIX}/matters/{matter_id}/history",
        headers=HEADERS,
    )

    result["history_evidence"] = request_evidence(saved)

    if saved.status_code == 200:
        items = saved.json()

        if isinstance(items, dict):
            items = items.get("items", [])

        exists = bool(history_id) and any(
            item.get("id") == history_id for item in items
        )

        result["history_status"] = (
            "PASS" if exists else "FAIL"
        )
    else:
        result["history_status"] = "FAIL"

    if result["history_status"] != "PASS":
        result["errors"].append("Research history not verified")

    result["technical_status"] = (
        "FAIL" if result["errors"] else "PASS"
    )

    return result


def main():
    verify_environment()

    dataset = json.loads(
        DATASET.read_text(encoding="utf-8-sig")
    )

    questions = dataset["questions"]

    assert len(questions) == 30
    assert [q["id"] for q in questions] == [
        f"Q{i:02d}" for i in range(1, 31)
    ]

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    OUTPUT.mkdir(parents=True, exist_ok=True)

    results = []

    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json().get("database") is True
        assert health.json().get("ai_enabled") is False

        me = client.get(f"{PREFIX}/me", headers=HEADERS)
        assert me.status_code == 200
        assert me.json().get("can_write") is True

        for question in questions:
            try:
                result = run_case(client, question, run_id)
            except Exception as exc:
                result = {
                    "id": question["id"],
                    "technical_status": "ERROR",
                    "real_ai_status": "NOT_TESTED",
                    "legal_review_status": "PENDING",
                    "acceptance_status": "NOT_EVALUATED",
                    "errors": [str(exc)],
                }

            results.append(result)

            print(
                f"{result['id']} | "
                f"API: {result['technical_status']} | "
                f"Retrieval: {result.get('retrieval_status')} | "
                f"Recall@10: {result.get('recall_at_10')} | "
                f"History: {result.get('history_status')}"
            )

    recalls = [
        r["recall_at_10"]
        for r in results
        if r.get("recall_at_10") is not None
    ]

    summary = {
        "total_questions": len(results),
        "technical_pass": sum(
            r["technical_status"] == "PASS" for r in results
        ),
        "technical_fail": sum(
            r["technical_status"] == "FAIL" for r in results
        ),
        "technical_error": sum(
            r["technical_status"] == "ERROR" for r in results
        ),
        "recall_evaluated_questions": len(recalls),
        "macro_recall_at_10": (
            round(sum(recalls) / len(recalls), 4)
            if recalls else None
        ),
        "history_pass": sum(
            r.get("history_status") == "PASS" for r in results
        ),
        "real_ai_tested": 0,
        "legal_review_status": "PENDING",
        "acceptance_status": "NOT_EVALUATED",
    }

    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        text=True,
    ).strip()

    report = {
        "task": "SCRUM-60",
        "run_id": run_id,
        "commit": commit,
        "snapshot": "v2.1-scrum58",
        "mode": "OFFLINE_AI_DISABLED",
        "database": "scrum60_ai_acceptance.db",
        "summary": summary,
        "results": results,
    }

    json_path = OUTPUT / f"acceptance_offline_{run_id}.json"
    csv_path = OUTPUT / f"acceptance_offline_{run_id}.csv"

    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    fields = [
        "id",
        "category",
        "tax_period",
        "technical_status",
        "retrieval_status",
        "retrieved_count",
        "recall_at_10",
        "metadata_status",
        "history_status",
        "offline_behavior",
        "search_latency_ms",
        "research_latency_ms",
        "real_ai_status",
        "legal_review_status",
        "acceptance_status",
        "errors",
    ]

    with csv_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(
            file, fieldnames=fields, extrasaction="ignore"
        )
        writer.writeheader()

        for result in results:
            writer.writerow(result)

    print("-" * 60)
    print(json.dumps(summary, indent=2))
    print("JSON:", json_path)
    print("CSV:", csv_path)


if __name__ == "__main__":
    main()
