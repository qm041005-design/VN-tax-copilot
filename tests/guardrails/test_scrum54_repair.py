"""SCRUM-54: phản hồi sai cấu trúc -> sửa có kiểm soát (tùy chọn) hoặc chặn với mã rõ ràng."""
import copy
import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from ai_engine.guardrails import EvidenceAssessment, ResearchContext, run_guarded_research
from ai_engine.guardrails.contract import validate_output
from ai_engine.guardrails.provider_errors import InvalidModelOutput, SafeProviderError
from ai_engine.guardrails.repair import generate_with_repair, repair_attempts
from ai_engine.synthesis.backend_adapter import make_guarded_generator

PASSAGE = {"passage_id": "s1", "text": "Điều 9. Thuế suất 10% áp dụng đối với hàng hóa, dịch vụ.",
           "legal_identifier": "48/2024/QH15", "effective_date": "2025-07-01", "version": "v1",
           "status": "CON_HIEU_LUC", "dieu": "9"}
SAFE_INPUT = SimpleNamespace(query="Điều 9 Luật 48/2024/QH15 quy định gì?", passages=[PASSAGE],
                             material_facts="", tax_period="2025")
BAD_MARKER = "NOI-DUNG-SAI-KHONG-DUOC-GUI-LAI"


def good():
    sections = {k: [] for k in ("issue", "facts", "authority", "analysis", "limitations", "next_steps")}
    sections["authority"] = [{"text": "Theo Điều 9 Luật 48/2024/QH15, thuế suất phổ thông là 10%.", "citation_ids": ["s1"]}]
    sections["analysis"] = [{"text": "Áp dụng Điều 9.", "citation_ids": ["s1"]}]
    return {"status": "draft", "sections": sections, "warnings": [], "clarification_questions": []}


def bad_missing_sections():
    return {"status": "draft", "warnings": [], "clarification_questions": [], "note": BAD_MARKER}


def bad_unknown_citation():
    data = good()
    data["sections"]["analysis"][0]["citation_ids"] = ["khong-ton-tai"]
    return data


class RepairLoopTests(unittest.TestCase):
    MESSAGES = [{"role": "system", "content": "sys"}, {"role": "user", "content": "{\"question\": \"q\"}"}]

    def run_loop(self, outputs, attempts):
        complete = Mock(side_effect=outputs)
        messages = copy.deepcopy(self.MESSAGES)
        try:
            result = generate_with_repair(complete, messages, ("s1",), validate_output, attempts=attempts)
        except Exception as error:  # noqa: BLE001 - kiểm tra loại lỗi bên dưới
            result = error
        return result, complete, messages

    def test_valid_first_try_makes_one_call(self):
        result, complete, _ = self.run_loop([good()], attempts=2)
        self.assertEqual(result["status"], "draft")
        self.assertEqual(complete.call_count, 1)

    def test_malformed_then_repaired(self):
        result, complete, original = self.run_loop([bad_missing_sections(), good()], attempts=1)
        self.assertEqual((result["status"], complete.call_count), ("draft", 2))
        first, second = (c.args[0] for c in complete.call_args_list)
        self.assertEqual(first, self.MESSAGES)
        self.assertEqual(original, self.MESSAGES)                      # không sửa danh sách gốc
        self.assertTrue(second[-1]["content"].startswith(self.MESSAGES[-1]["content"]))
        self.assertIn("[SỬA LỖI]", second[-1]["content"])
        self.assertIn("s1", second[-1]["content"])
        self.assertNotIn(BAD_MARKER, repr(second))                      # không chép lại phản hồi sai
        self.assertEqual(second[0], self.MESSAGES[0])

    def test_unknown_citation_repaired_with_static_reason(self):
        _, complete, _ = self.run_loop([bad_unknown_citation(), good()], attempts=1)
        self.assertIn("citation outside allowed sources", complete.call_args_list[1].args[0][-1]["content"])

    def test_json_parse_error_uses_generic_reason(self):
        _, complete, _ = self.run_loop(["{not json 0123456789", good()], attempts=1)
        hint = complete.call_args_list[1].args[0][-1]["content"]
        self.assertIn("sai cấu trúc", hint)
        self.assertNotIn("0123456789", hint)

    def test_transport_invalid_output_is_repaired(self):
        result, complete, _ = self.run_loop([SafeProviderError("provider_invalid_output"), good()], attempts=1)
        self.assertEqual((result["status"], complete.call_count), ("draft", 2))
        self.assertIn("JSON hợp lệ", complete.call_args_list[1].args[0][-1]["content"])

    def test_exhausted_raises_invalid_model_output(self):
        result, complete, _ = self.run_loop([bad_missing_sections()] * 3, attempts=1)
        self.assertIsInstance(result, InvalidModelOutput)
        self.assertIsInstance(result, ValueError)                       # tương thích mã cũ bắt ValueError
        self.assertEqual((complete.call_count, str(result)), (2, "invalid model output"))

    def test_attempts_capped_at_two(self):
        result, complete, _ = self.run_loop([bad_missing_sections()] * 9, attempts=99)   # 99 -> không hợp lệ -> 0
        self.assertEqual(complete.call_count, 1)
        result, complete, _ = self.run_loop([bad_missing_sections()] * 9, attempts=2)
        self.assertEqual(complete.call_count, 3)

    def test_exhausted_transport_failure_keeps_provider_code(self):
        result, _, _ = self.run_loop([SafeProviderError("provider_invalid_output")] * 2, attempts=1)
        self.assertEqual(getattr(result, "code", None), "provider_invalid_output")

    def test_infrastructure_errors_are_never_repaired(self):
        for code in ("provider_timeout", "provider_rate_limit", "provider_quota", "provider_auth", "provider_http"):
            with self.subTest(code=code):
                result, complete, _ = self.run_loop([SafeProviderError(code), good()], attempts=2)
                self.assertEqual((getattr(result, "code", None), complete.call_count), (code, 1))

    def test_default_is_off_and_env_is_validated(self):
        for value, expected in ((None, 0), ("1", 1), ("2", 2), ("3", 0), ("-1", 0), ("x", 0), ("", 0)):
            with self.subTest(value=value):
                env = {k: v for k, v in os.environ.items() if k != "RESEARCH_AI_REPAIR_RETRIES"}
                if value is not None:
                    env["RESEARCH_AI_REPAIR_RETRIES"] = value
                with patch.dict(os.environ, env, clear=True):
                    self.assertEqual(repair_attempts(), expected)

    def test_assistant_last_message_gets_new_user_hint(self):
        messages = [{"role": "user", "content": "q"}, {"role": "assistant", "content": "a"}]
        complete = Mock(side_effect=[bad_missing_sections(), good()])
        generate_with_repair(complete, messages, ("s1",), validate_output, attempts=1)
        sent = complete.call_args_list[1].args[0]
        self.assertEqual((len(sent), sent[-1]["role"]), (3, "user"))


class AdapterAndFlowTests(unittest.TestCase):
    def flow(self, complete, **kwargs):
        assess = Mock(return_value=[EvidenceAssessment("s1", True, "sufficient")])
        generate = make_guarded_generator(complete, **kwargs)
        return run_guarded_research(SAFE_INPUT.query, [PASSAGE], ResearchContext("2025"), assess=assess, generate=generate)

    def test_default_blocks_malformed_with_precise_reason(self):
        complete = Mock(side_effect=[bad_missing_sections(), good()])
        result = self.flow(complete)
        self.assertEqual((result.status, result.reason), ("abstain", "invalid_citations_or_output"))
        self.assertEqual(complete.call_count, 1)

    def test_repair_enabled_recovers(self):
        complete = Mock(side_effect=[bad_unknown_citation(), good()])
        result = self.flow(complete, repair_attempts=1)
        self.assertEqual((result.status, complete.call_count), ("draft", 2))

    def test_repair_enabled_still_blocks_when_unfixable(self):
        complete = Mock(side_effect=[bad_missing_sections()] * 2)
        result = self.flow(complete, repair_attempts=1)
        self.assertEqual((result.status, result.reason, complete.call_count), ("abstain", "invalid_citations_or_output", 2))

    def test_provider_invalid_output_reason_unchanged(self):
        result = self.flow(Mock(side_effect=SafeProviderError("provider_invalid_output")))
        self.assertEqual((result.status, result.reason), ("abstain", "provider_invalid_output"))

    def test_signature_stays_backward_compatible(self):
        generate = make_guarded_generator(Mock(return_value=good()))
        self.assertEqual(generate(SAFE_INPUT)["status"], "draft")
        with self.assertRaises(TypeError):
            make_guarded_generator("not callable")


if __name__ == "__main__":
    unittest.main()
