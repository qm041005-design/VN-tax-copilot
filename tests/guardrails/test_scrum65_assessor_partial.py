"""SCRUM-65: GPT chỉ trả một phần số đoạn (vd 3/10) không còn làm hỏng cả yêu cầu, và không làm yếu cổng căn cứ."""
import copy
import unittest
from unittest.mock import Mock

from ai_engine.guardrails import ResearchContext, SafeResearchInput, run_guarded_research
from ai_engine.guardrails.llm_assessor import PROMPT, make_assessor
from ai_engine.guardrails.provider_errors import SafeProviderError
from ai_engine.synthesis.backend_adapter import make_guarded_generator


def passage(n):
    return {"passage_id": "s%d" % n, "text": "Điều %d. Nội dung giả lập số %d" % (n, n), "legal_identifier": "99/2099/QH99",
            "effective_date": "2099-01-01", "version": "v1", "status": "CON_HIEU_LUC", "dieu": str(n)}


PASSAGES = [passage(n) for n in range(1, 11)]


def reply(entries, **flags):
    base = {"context_complete": True, "query_supported": True, "conflicts_resolved": True}
    base.update(flags)
    return {**base, "assessments": [{"passage_id": i, "sufficient": ok, "reason_code": "sufficient" if ok else "irrelevant"}
                                   for i, ok in entries]}


def safe():
    return SafeResearchInput("Điều 3 Luật 99/2099/QH99 quy định gì?", "2099", "", tuple(copy.deepcopy(PASSAGES)))


class PartialAssessmentTests(unittest.TestCase):
    def assess(self, data):
        return make_assessor(lambda messages: data)(safe())

    def test_three_of_ten_is_accepted_and_the_rest_are_not_evidence(self):
        result = self.assess(reply([("s3", True), ("s1", False), ("s7", False)]))
        self.assertEqual(len(result), 10)
        self.assertEqual([a.passage_id for a in result if a.sufficient is True], ["s3"])
        missing = [a for a in result if a.reason_code == "not_assessed"]
        self.assertEqual(sorted(a.passage_id for a in missing), ["s10", "s2", "s4", "s5", "s6", "s8", "s9"])
        self.assertTrue(all(a.sufficient is None for a in missing))
        self.assertEqual({a.passage_id for a in result}, {p["passage_id"] for p in PASSAGES})

    def test_query_level_flags_still_override_the_returned_entries(self):
        for flag, code in (("context_complete", "missing_facts"), ("query_supported", "unsupported"), ("conflicts_resolved", "conflict")):
            with self.subTest(flag=flag):
                result = self.assess(reply([("s3", True), ("s4", True)], **{flag: False}))
                self.assertFalse(any(a.sufficient for a in result))
                self.assertEqual({a.reason_code for a in result if a.passage_id in ("s3", "s4")}, {code})

    def test_still_rejects_malformed_replies(self):
        good = reply([("s3", True)])
        bad = [
            {**good, "assessments": []},                                                   # không trả đoạn nào
            reply([("s3", True), ("s3", False)]),                                          # trùng ID
            reply([("khong-co", True)]),                                                   # ID lạ
            reply([("s%d" % n, False) for n in range(1, 11)] + [("s11", True)]),          # thừa ID
            {**good, "assessments": [{"passage_id": "s3", "sufficient": True, "reason_code": "irrelevant"}]},
            {**good, "assessments": [{"passage_id": "s3", "sufficient": "true", "reason_code": "sufficient"}]},
            {**good, "assessments": [{"passage_id": "s3", "sufficient": True, "reason_code": "sufficient", "extra": 1}]},
            {**good, "extra": True},
        ]
        for data in bad:
            with self.subTest(data=str(data)[:80]), self.assertRaises(SafeProviderError):
                self.assess(data)

    def test_full_coverage_still_works_and_order_is_kept(self):
        result = self.assess(reply([("s%d" % n, n == 2) for n in range(1, 11)]))
        self.assertEqual([a.passage_id for a in result], ["s%d" % n for n in range(1, 11)])
        self.assertEqual([a.reason_code for a in result].count("not_assessed"), 0)

    def test_unready_metadata_still_blocks_before_provider(self):
        data = copy.deepcopy(PASSAGES)
        data[4]["status"] = "CHUA_XAC_DINH"
        complete = Mock()
        result = make_assessor(complete)(SafeResearchInput("q", "2099", "", tuple(data)))
        self.assertTrue(all(a.sufficient is None for a in result))
        complete.assert_not_called()

    def test_prompt_allows_omission_but_requires_at_least_one(self):
        self.assertIn("được bỏ qua", PROMPT)
        self.assertIn("ít nhất một đoạn", PROMPT)
        self.assertNotIn("Giữ đủ mỗi ID", PROMPT)


class EndToEndTests(unittest.TestCase):
    def flow(self, assessment):
        def complete(messages):
            if messages[0]["content"] == PROMPT:
                return assessment
            ids = [p["passage_id"] for p in __import__("json").loads(messages[-1]["content"])["passages"]]
            sections = {k: [] for k in ("issue", "facts", "authority", "analysis", "limitations", "next_steps")}
            sections["authority"] = [{"text": "Theo Điều 3 99/2099/QH99, nội dung liên quan được nêu.", "citation_ids": ids}]
            sections["analysis"] = [{"text": "Áp dụng Điều 3.", "citation_ids": ids}]
            self.generator_ids = ids
            return {"status": "draft", "sections": sections, "warnings": [], "clarification_questions": []}
        self.generator_ids = None
        return run_guarded_research("Điều 3 Luật 99/2099/QH99 quy định gì?", copy.deepcopy(PASSAGES), ResearchContext("2099"),
                                    assess=make_assessor(complete), generate=make_guarded_generator(complete))

    def test_three_of_ten_reaches_a_draft_citing_only_the_sufficient_passage(self):
        result = self.flow(reply([("s3", True), ("s1", False), ("s7", False)]))
        self.assertEqual(result.status, "draft")
        self.assertEqual(self.generator_ids, ["s3"])
        self.assertEqual(len(result.assessment_records), 10)                       # kiểm toán thấy đủ 10, kể cả đoạn chưa đánh giá
        self.assertEqual(sum(r["reason_code"] == "not_assessed" for r in result.assessment_records), 7)

    def test_nothing_sufficient_still_abstains_not_errors(self):
        result = self.flow(reply([("s1", False), ("s2", False), ("s3", False)]))
        self.assertEqual((result.status, result.reason), ("abstain", "insufficient_evidence"))
        self.assertIsNone(self.generator_ids)


if __name__ == "__main__":
    unittest.main()
