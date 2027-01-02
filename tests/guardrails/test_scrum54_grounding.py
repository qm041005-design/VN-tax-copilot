import copy
import os
import unittest
from unittest.mock import Mock, patch

from ai_engine.guardrails import EvidenceAssessment, ResearchContext, run_guarded_research
from ai_engine.guardrails.grounding import check_grounding, section_warnings

TEXT = ("1. Thuế suất 10% áp dụng đối với hàng hóa, dịch vụ không thuộc đối tượng quy định tại Điều 9.\n"
        "2. Mức thuế suất 5% áp dụng đối với nước sạch phục vụ sản xuất và sinh hoạt.")


def passage(pid="s1", **extra):
    data = dict(passage_id=pid, text=TEXT, legal_identifier="48/2024/QH15", effective_date="2025-07-01",
                version="v1", status="CON_HIEU_LUC", dieu="9", khoan=None, diem=None)
    data.update(extra)
    return data


def payload(authority="Theo Điều 9 Luật 48/2024/QH15, thuế suất phổ thông là 10%.",
            analysis="Áp dụng Điều 9.", **sections):
    base = {k: [] for k in ("issue", "facts", "authority", "analysis", "limitations", "next_steps")}
    base["authority"] = [{"text": authority, "citation_ids": ["s1"]}]
    base["analysis"] = [{"text": analysis, "citation_ids": ["s1"]}]
    base.update(sections)
    return {"status": "draft", "sections": base, "clarification_questions": [], "warnings": []}


class CheckGroundingTests(unittest.TestCase):
    def test_correct_references_pass(self):
        self.assertEqual(check_grounding(payload(), [passage()]), [])

    def test_article_from_another_provision_is_flagged(self):
        p = payload(authority="Theo Điều 5 Luật 48/2024/QH15, thuế suất là 10%.")
        self.assertEqual(check_grounding(p, [passage()]), ["article_not_in_cited_sources"])

    def test_wrong_document_number_is_flagged(self):
        p = payload(authority="Theo Điều 9 Luật 99/2030/QH99, thuế suất là 10%.")
        self.assertEqual(check_grounding(p, [passage()]), ["document_not_in_cited_sources"])

    def test_identifier_variants_match(self):
        p = payload(authority="Theo điều 9 của Luật số 48/2024/qh15.")
        self.assertEqual(check_grounding(p, [passage()]), [])

    def test_clause_from_leading_numbers_and_unknown_clause(self):
        ok = payload(authority="Khoản 2 Điều 9 quy định mức 5% cho nước sạch.")
        bad = payload(authority="Khoản 7 Điều 9 quy định mức 5% cho nước sạch.")
        self.assertEqual(check_grounding(ok, [passage()]), [])
        self.assertEqual(check_grounding(bad, [passage()]), ["clause_not_in_cited_sources"])

    def test_clause_metadata_counts(self):
        p = payload(authority="Theo khoản 3 Điều 9 thì áp dụng.")
        self.assertEqual(check_grounding(p, [passage(khoan="3")]), [])

    def test_point_flagged_when_absent(self):
        p = payload(authority="Theo điểm c khoản 2 Điều 9 thì áp dụng.")
        self.assertEqual(check_grounding(p, [passage()]), ["point_not_in_cited_sources"])

    def test_verbatim_quote_passes_and_fabricated_quote_fails(self):
        ok = payload(authority="Luật quy định “Mức thuế suất 5% áp dụng đối với nước sạch” tại Điều 9.")
        fake = payload(authority="Luật quy định “Mức thuế suất 0% áp dụng đối với mọi hàng hóa” tại Điều 9.")
        self.assertEqual(check_grounding(ok, [passage()]), [])
        self.assertEqual(check_grounding(fake, [passage()]), ["quote_not_in_cited_sources"])

    def test_short_quotes_ignored(self):
        self.assertEqual(check_grounding(payload(authority="Thuế “GTGT” theo Điều 9."), [passage()]), [])

    def test_only_cited_passages_count(self):
        other = passage("s2", dieu="5", text="Điều 5 quy định khác.")
        p = payload(authority="Theo Điều 5 thì áp dụng.")
        self.assertEqual(check_grounding(p, [passage(), other]), ["article_not_in_cited_sources"])
        p["sections"]["authority"][0]["citation_ids"] = ["s2"]
        self.assertEqual(check_grounding(p, [passage(), other]), [])

    def test_other_sections_not_checked(self):
        p = payload(next_steps=[{"text": "Đối chiếu thêm Điều 77 Nghị định 70/2025/NĐ-CP.", "citation_ids": []}])
        self.assertEqual(check_grounding(p, [passage()]), [])

    def test_issue_codes_do_not_echo_model_text(self):
        p = payload(authority="Theo Điều 5 Luật 99/2030/QH99 “nội dung bịa rất dài không có trong nguồn”.")
        self.assertNotIn("99/2030", " ".join(check_grounding(p, [passage()])))


class SectionWarningTests(unittest.TestCase):
    def test_empty_optional_sections_warn(self):
        warnings = section_warnings(payload())
        self.assertEqual(len(warnings), 4)
        self.assertTrue(all("chưa có nội dung" in w for w in warnings))

    def test_complete_draft_has_no_warning(self):
        full = {k: [{"text": "x", "citation_ids": []}] for k in ("issue", "facts", "limitations", "next_steps")}
        self.assertEqual(section_warnings(payload(**full)), [])


class FlowTests(unittest.TestCase):
    def run_flow(self, data):
        assess = Mock(return_value=[EvidenceAssessment("s1", True, "sufficient")])
        return run_guarded_research("Thuế suất GTGT phổ thông theo Luật 48/2024/QH15?", [passage()],
                                    ResearchContext("2025"), assess=assess, generate=Mock(return_value=data))

    def test_grounded_draft_passes_with_completeness_warnings(self):
        result = self.run_flow(payload())
        self.assertEqual(result.status, "draft")
        text = " ".join(result.payload["warnings"])
        self.assertIn("Vấn đề pháp lý", text)
        self.assertIn("Bước nghiên cứu tiếp theo", text)

    def test_misattributed_article_blocked(self):
        result = self.run_flow(payload(authority="Theo Điều 5 Luật 48/2024/QH15 thuế suất là 10%."))
        self.assertEqual((result.status, result.reason), ("abstain", "ungrounded_reference"))

    def test_fabricated_quote_blocked(self):
        result = self.run_flow(payload(authority="Luật quy định “Thuế suất bằng không với mọi giao dịch hợp pháp”."))
        self.assertEqual(result.reason, "ungrounded_reference")

    def test_warn_mode_keeps_draft_with_warning(self):
        with patch.dict(os.environ, {"RESEARCH_GROUNDING_MODE": "warn"}):
            result = self.run_flow(payload(authority="Theo Điều 5 Luật 48/2024/QH15 thuế suất là 10%."))
        self.assertEqual(result.status, "draft")
        self.assertTrue(any("article_not_in_cited_sources" in w for w in result.payload["warnings"]))


if __name__ == "__main__":
    unittest.main()
