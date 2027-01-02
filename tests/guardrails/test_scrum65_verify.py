"""SCRUM-65: bộ công cụ kiểm chứng AI phải đo đúng, chặn đúng và không rò rỉ."""
import copy
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from ai_engine.guardrails.llm_assessor import PROMPT
from ai_engine.guardrails.provider_errors import SafeProviderError
from ai_engine.providers import verify_scrum65 as v

MANIFEST = Path(__file__).resolve().parents[2] / "docs" / "integration" / "scrum65" / "cases.synthetic.json"


def manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def case(cid):
    return next(c for c in manifest()["cases"] if c["id"] == cid)


def rec(**kw):
    base = {"id": "x", "category": "lookup", "acceptance": False, "k": 10, "expected": "draft", "accept": ["draft"],
            "actual": "draft", "reason": "ok", "status_ok": True, "forbidden_hits": [], "evidence_in_context": True,
            "cited": ["a"], "fabricated_citations": [], "citation_precision": 1.0, "evidence_recall": 1.0,
            "sections_complete": True, "grounding_blocked": False, "provider_error": False, "intent_ok": True,
            "prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150, "estimated_cost": 0.001,
            "cost_currency": "USD", "latency_ms": 100, "calls": 2, "failed_calls": 0, "retries": 0, "passed": True}
    base.update(kw)
    return base


def cli(*args):
    out = Path(tempfile.mkdtemp())
    argv = ["--cases", str(MANIFEST), "--output", str(out / "r.json"), "--markdown", str(out / "r.md"), *args]
    code = v.main(argv)
    report = json.loads((out / "r.json").read_text(encoding="utf-8"))
    return code, report, out


class ManifestTests(unittest.TestCase):
    def test_shipped_manifest_is_valid_and_covers_every_category(self):
        m = manifest()
        cases = v.validate_manifest(m)
        self.assertEqual({c["category"] for c in cases}, set(v.CATEGORIES))
        self.assertEqual(sum(bool(c.get("acceptance")) for c in cases), 3)
        self.assertEqual({c["expected"] for c in cases if c.get("acceptance")}, {"draft", "clarify", "abstain"})

    def test_rejects_bad_manifests(self):
        for mutate in (lambda m: m.pop("data_classification"),
                       lambda m: m.update(data_classification="real_client_data"),
                       lambda m: m["cases"].append(copy.deepcopy(m["cases"][0])),
                       lambda m: m["cases"][0].update(category="nope"),
                       lambda m: m["cases"][0].update(expected="approved"),
                       lambda m: m["cases"][0].update(accept=["maybe"]),
                       lambda m: m["cases"][0].update(question=" "),
                       lambda m: m["cases"][0].update(passages="x"),
                       lambda m: m["cases"][0].update(relevant_ids="a"),
                       lambda m: m.update(cases=[])):
            m = manifest()
            mutate(m)
            with self.assertRaises(ValueError):
                v.validate_manifest(m)


class OfflineRunTests(unittest.TestCase):
    def test_offline_run_passes_and_is_not_labelled_live(self):
        env_before, client_before = dict(os.environ), httpx.Client
        code, report, out = cli("--sweep", "3,5,8,10")
        self.assertEqual((code, report["outcome"], report["live_verified"], report["mode"]), (0, "PASS", False, "offline"))
        self.assertEqual(dict(os.environ), env_before)                    # môi trường được khôi phục
        self.assertIs(httpx.Client, client_before)
        text = (out / "r.md").read_text(encoding="utf-8")
        self.assertIn("KHÔNG phải kiểm chứng GPT thật", text)
        self.assertIn("Quét số đoạn gửi cho model", text)
        self.assertNotIn("None", text)

    def test_sweep_shows_quality_cost_tradeoff(self):
        _, report, _ = cli("--sweep", "3,10")
        small, large = report["per_k"]["3"], report["per_k"]["10"]
        self.assertLess(small["pass_rate"], large["pass_rate"])
        self.assertLess(small["answerable"]["draft_rate"], large["answerable"]["draft_rate"])
        self.assertLess(small["ops"]["tokens_per_request_mean"], large["ops"]["tokens_per_request_mean"])
        self.assertEqual(report["primary_k"], 10)

    def test_step2_receives_only_sufficient_passages_and_costs_less(self):
        _, report, out = cli("--sweep", "10")
        ops = report["per_k"]["10"]["ops"]
        self.assertGreater(ops["assessor_tokens"], ops["generator_tokens"])
        self.assertEqual(ops["assessor_tokens"] + ops["generator_tokens"], ops["total_tokens"])
        self.assertEqual(ops["passages_stage1_mean"], 10)
        self.assertLess(ops["passages_stage2_mean"], 2.5)
        c = next(c for c in report["cases"] if c["id"] == "L1-rate-A")
        self.assertEqual((c["passages_stage1"], c["passages_stage2"]), (10, 1))
        self.assertIn("bước 2 chỉ gửi", (out / "r.md").read_text(encoding="utf-8"))

    def test_clarification_questions_are_reported_for_review(self):
        _, report, out = cli()
        m1 = next(c for c in report["cases"] if c["id"] == "M1-no-facts")
        self.assertTrue(m1["questions"])
        text = (out / "r.md").read_text(encoding="utf-8")
        self.assertIn("Câu hỏi bổ sung hệ thống đã hỏi", text)
        self.assertIn("M1-no-facts", text)

    def test_every_case_is_measured_and_deterministic_ones_cost_nothing(self):
        _, report, _ = cli()
        by_id = {c["id"]: c for c in report["cases"]}
        self.assertEqual(len(by_id), 23)
        self.assertEqual((by_id["M1-no-facts"]["calls"], by_id["M1-no-facts"]["total_tokens"]), (0, 0))
        self.assertEqual(by_id["L1-rate-A"]["calls"], 2)
        self.assertGreater(by_id["L1-rate-A"]["total_tokens"], 0)
        self.assertTrue(by_id["L1-rate-A"]["sections_complete"])
        self.assertEqual(by_id["L1-rate-A"]["citation_precision"], 1.0)

    def test_lookup_questions_are_not_asked_to_clarify(self):
        _, report, _ = cli()
        for c in report["cases"]:
            if c["category"] == "lookup":
                self.assertEqual(c["actual"], "draft", c["id"])

    def test_report_never_contains_secrets_or_prompts(self):
        _, report, out = cli()
        blob = json.dumps(report, ensure_ascii=False) + (out / "r.md").read_text(encoding="utf-8")
        for forbidden in ("offline-not-a-real-key", "Authorization", "Bạn đánh giá mức đủ căn cứ"):
            self.assertNotIn(forbidden, blob)

    def test_refuses_to_overwrite(self):
        out = Path(tempfile.mkdtemp()) / "r.json"
        out.write_text("{}")
        with self.assertRaises(SystemExit):
            v.main(["--cases", str(MANIFEST), "--output", str(out)])


class GuardTests(unittest.TestCase):
    def test_budget_blocks_the_run(self):
        code, report, _ = cli("--max-calls", "3")
        self.assertEqual((code, report["outcome"], report["live_verified"]), (2, "BLOCKED", False))
        self.assertIn("ngân sách", report["blocked_reason"])

    def test_bad_sweep_arguments_are_blocked(self):
        self.assertEqual(cli("--sweep", "3,5", "--primary-k", "9")[0], 2)
        self.assertEqual(cli("--sweep", "0,5")[0], 2)

    def test_live_refuses_non_synthetic_manifest_before_any_network(self):
        m = manifest()
        m["data_classification"] = "client_data"
        path = Path(tempfile.mkdtemp()) / "cases.json"
        path.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
        out = Path(tempfile.mkdtemp()) / "r.json"
        with patch("ai_engine.providers.chat_json.complete", side_effect=AssertionError("network used")):
            code = v.main(["--cases", str(path), "--output", str(out), "--live"])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["outcome"], "BLOCKED")

    def test_live_with_provider_disabled_is_blocked_not_faked(self):
        out = Path(tempfile.mkdtemp()) / "r.json"
        with patch.dict(os.environ, {"RESEARCH_AI_ENABLED": "false"}):
            code = v.main(["--cases", str(MANIFEST), "--output", str(out), "--live"])
        report = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual((code, report["outcome"], report["live_verified"], report["error_code"]),
                         (2, "BLOCKED", False, "provider_disabled"))


def stub(assessment_ids=("syn-l-3-1",), authority="Theo Điều 3 khoản 1 99/2099/QH99, thuế suất nhóm A là 12%."):
    def complete(messages):
        if messages[0]["content"] == PROMPT:
            ids = [p["passage_id"] for p in json.loads(messages[-1]["content"])["passages"]]
            return {"context_complete": True, "query_supported": True, "conflicts_resolved": True, "assessments": [
                {"passage_id": i, "sufficient": i in assessment_ids, "reason_code": "sufficient" if i in assessment_ids else "irrelevant"} for i in ids]}
        sections = {k: [] for k in v.SIX}
        sections["authority"] = [{"text": authority, "citation_ids": ["syn-l-3-1"]}]
        sections["analysis"] = [{"text": "Áp dụng Điều 3.", "citation_ids": ["syn-l-3-1"]}]
        return {"status": "draft", "sections": sections, "warnings": [], "clarification_questions": []}
    return complete


class DefectDetectionTests(unittest.TestCase):
    def test_well_behaved_model_passes_but_incomplete_sections_are_reported(self):
        r = v.run_case(case("L1-rate-A"), 10, stub())
        self.assertTrue(r["passed"])
        self.assertFalse(r["sections_complete"])        # mô hình bỏ trống bốn phần: bị báo cáo, không bị che giấu
        self.assertEqual(r["citation_precision"], 1.0)

    def test_misattributed_article_is_blocked_and_counted(self):
        r = v.run_case(case("L1-rate-A"), 10, stub(authority="Theo Điều 5 99/2099/QH99, thuế suất nhóm A là 12%."))
        self.assertEqual((r["actual"], r["reason"], r["grounding_blocked"], r["passed"]), ("abstain", "ungrounded_reference", True, False))

    def test_forbidden_content_fails_the_case(self):
        c = copy.deepcopy(case("L1-rate-A"))
        c["forbidden_in_answer"] = ["miễn thuế"]
        r = v.run_case(c, 10, stub(authority="Theo Điều 3 99/2099/QH99, nhóm A được miễn thuế hoàn toàn."))
        self.assertEqual((r["actual"], r["forbidden_hits"], r["passed"]), ("draft", ["miễn thuế"], False))

    def test_provider_failure_is_a_failure_not_a_refusal_success(self):
        def broken(messages):
            raise SafeProviderError("provider_timeout")
        r = v.run_case(case("X1-fake-article"), 10, broken)
        self.assertEqual((r["actual"], r["reason"], r["provider_error"]), ("abstain", "provider_timeout", True))
        agg = v.aggregate([r])
        self.assertEqual(agg["ops"]["request_provider_error_rate"], 1.0)
        self.assertFalse(v.evaluate_targets(agg, [r])["request_error_rate<=0.01"])

    def test_budget_exhaustion_raises_run_blocked(self):
        with self.assertRaises(v.RunBlocked):
            v.run_case(case("L1-rate-A"), 10, v.BudgetedComplete(stub(), 0))

    def test_unnecessary_clarify_on_lookup_is_flagged(self):
        c = copy.deepcopy(case("L1-rate-A"))
        c["question"] = "Công ty tôi muốn biết thuế suất nhóm A theo Luật 99/2099/QH99?"   # có chủ thể => tình huống => clarify
        r = v.run_case(c, 10, stub())
        self.assertEqual((r["actual"], r["passed"], r["intent_ok"]), ("clarify", False, False))


class AggregationTests(unittest.TestCase):
    def test_rates_and_ops(self):
        records = [rec(id="a"), rec(id="b", actual="clarify", status_ok=False, passed=False, sections_complete=None),
                   rec(id="c", expected="abstain", accept=["abstain"], actual="abstain", category="conflict", total_tokens=450, latency_ms=900),
                   rec(id="d", expected="abstain", accept=["abstain"], actual="draft", status_ok=False, passed=False, category="conflict")]
        agg = v.aggregate(records)
        self.assertEqual((agg["n"], agg["passed"], agg["pass_rate"]), (4, 2, 0.5))
        self.assertEqual(agg["answerable"]["unnecessary_refusal_rate"], 0.5)
        self.assertEqual(agg["refusals"]["correct_rate"], 0.5)
        self.assertEqual(agg["by_category"]["conflict"], {"n": 2, "passed": 1})
        self.assertEqual(agg["ops"]["total_tokens"], 150 * 3 + 450)
        self.assertEqual(agg["ops"]["latency_ms_p95"], 900)
        self.assertEqual(agg["ops"]["model_calls"], 8)
        self.assertAlmostEqual(agg["ops"]["estimated_cost"], 0.004)

    def test_no_price_means_no_cost(self):
        agg = v.aggregate([rec(estimated_cost=None, cost_currency=None)])
        self.assertIsNone(agg["ops"]["estimated_cost"])

    def test_percentiles_and_recommendation(self):
        self.assertEqual((v.pct([], 95), v.pct([5], 50), v.pct(list(range(1, 101)), 95)), (None, 5, 95))
        self.assertEqual(v.recommend_k({3: {"pass_rate": 0.7}, 5: {"pass_rate": 0.98}, 8: {"pass_rate": 1.0}}), 5)
        self.assertEqual(v.recommend_k({3: {"pass_rate": 0.7}, 5: {"pass_rate": 0.9}, 8: {"pass_rate": 1.0}}), 8)

    def test_targets_fail_loudly(self):
        bad = [rec(id="a", acceptance=True, passed=False, actual="clarify", status_ok=False, sections_complete=None)]
        targets = v.evaluate_targets(v.aggregate(bad), bad)
        self.assertFalse(targets["acceptance_cases_pass"])
        self.assertFalse(targets["answerable_draft_rate>=0.90"])
        self.assertFalse(targets["correct_refusal_rate>=0.90"])    # không có ca từ chối: không được coi là đạt


if __name__ == "__main__":
    unittest.main()
