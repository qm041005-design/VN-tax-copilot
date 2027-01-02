import unittest
from unittest.mock import Mock

from ai_engine.guardrails import EvidenceAssessment, ResearchContext, run_guarded_research
from ai_engine.guardrails.intent import LOOKUP, SITUATIONAL, classify_intent

LOOKUPS = [
    "Thuế suất GTGT phổ thông theo Luật 48/2024/QH15 là bao nhiêu?",
    "Điều kiện xác định cá nhân cư trú theo Luật TNCN 109/2025/QH15 là gì?",
    "Điều 4 Luật Thuế TNDN 67/2025/QH15 quy định gì về thu nhập chịu thuế?",
    "Khoản 2 Điều 9 Nghị định 70/2025/NĐ-CP sửa đổi nội dung nào?",
    "Điều 4 Luật 99/2099/QH99 cho phép giảm thuế đối với trường hợp nào?",      # "trường hợp nào" là câu hỏi tra cứu
    "Những tình huống nào được miễn thuế theo Điều 6 Luật 99/2099/QH99?",
    "Luật 109/2025/QH15 có hiệu lực từ ngày nào và áp dụng cho kỳ tính thuế nào?",   # câu hỏi hiệu lực/kỳ áp dụng
    "Hiệu lực và kỳ áp dụng của Luật 109/2025 như thế nào?",                          # số hiệu rút gọn
    "Nghị định số 70/2025 có hiệu lực từ ngày nào?",
    "Kỳ tính thuế năm theo Điều 8 Luật 109/2025/QH15 được xác định thế nào?",
]
SITUATIONALS = [
    "Thuế suất GTGT của hàng hóa là bao nhiêu?",                          # không nêu điều khoản
    "Tôi có phải cá nhân cư trú không?",                                   # ngôi thứ nhất
    "Công ty tôi bán lô hàng 2 tỷ đồng, Điều 9 Luật 48/2024/QH15 áp dụng thế nào?",  # số tiền + chủ thể
    "Nếu hợp đồng ký ngày 15/03/2026 thì Điều 9 Luật 48/2024/QH15 có áp dụng không?",  # giả định + ngày
    "Theo Điều 9, khách hàng của chúng tôi có được khấu trừ không?",
    "Điều 9 Luật 48/2024/QH15: tôi, với tư cách cá nhân, có phải nộp thuế không?",  # dấu câu
    "Hãy tính thuế cho lô hàng theo Điều 3 Luật 99/2099/QH99",
    "Doanh thu tháng 3/2025 của tôi chịu thuế theo Luật 109/2025 thế nào?",           # "3/2025" là tháng, không phải số hiệu
    "Hiệu lực của Luật thuế mới ra sao, áp dụng cho tôi từ kỳ nào?",
    "Trong trường hợp này, Điều 4 Luật 99/2099/QH99 áp dụng thế nào?",      # trỏ vào một trường hợp cụ thể
    "Với tình huống sau, Điều 4 Luật 99/2099/QH99 có giảm thuế không?",
    "",
]


class IntentTests(unittest.TestCase):
    def test_pure_lookup_questions(self):
        for q in LOOKUPS:
            with self.subTest(q=q):
                self.assertEqual(classify_intent(q), LOOKUP)

    def test_default_is_situational(self):
        for q in SITUATIONALS:
            with self.subTest(q=q):
                self.assertEqual(classify_intent(q), SITUATIONAL)

    def test_explicit_context_forces_situational(self):
        q = LOOKUPS[0]
        self.assertEqual(classify_intent(q, scenario="goods_rate"), SITUATIONAL)
        self.assertEqual(classify_intent(q, case_facts={"goods_description": "x"}), SITUATIONAL)
        self.assertEqual(classify_intent(q, material_facts="Bên bán là doanh nghiệp A"), SITUATIONAL)

    def test_never_raises_on_bad_input(self):
        self.assertEqual(classify_intent(None), SITUATIONAL)  # type: ignore[arg-type]
        self.assertEqual(classify_intent(123), SITUATIONAL)   # type: ignore[arg-type]


class LookupFlowTests(unittest.TestCase):
    def setUp(self):
        self.sources = [{"passage_id": "s1", "text": "Nguồn giả lập", "legal_identifier": "48/2024/QH15",
                         "effective_date": "2025-07-01", "version": "v1", "status": "CON_HIEU_LUC"}]
        self.assess = Mock(return_value=[EvidenceAssessment("s1", True, "sufficient")])
        self.payload = {"status": "draft", "clarification_questions": [], "warnings": [],
                        "sections": {"issue": [{"text": "Vấn đề", "citation_ids": ["s1"]}],
                                     "facts": [], "limitations": [], "next_steps": [],
                                     "authority": [{"text": "Căn cứ", "citation_ids": ["s1"]}],
                                     "analysis": [{"text": "Phân tích", "citation_ids": ["s1"]}]}}
        self.generate = Mock(return_value=self.payload)

    def run_q(self, q, ctx):
        return run_guarded_research(q, self.sources, ctx, assess=self.assess, generate=self.generate)

    def test_lookup_without_facts_is_not_asked_to_clarify(self):
        r = self.run_q(LOOKUPS[0], ResearchContext("2025"))
        self.assertEqual(r.status, "draft")
        self.assess.assert_called_once()

    def test_situational_without_facts_still_clarifies_before_ai(self):
        r = self.run_q("Thuế suất GTGT của hàng hóa là bao nhiêu?", ResearchContext("2025"))
        self.assertEqual(r.status, "clarify")
        self.assess.assert_not_called()
        self.generate.assert_not_called()

    def test_lookup_still_requires_tax_period(self):
        r = self.run_q(LOOKUPS[0], ResearchContext(None))
        self.assertEqual(r.status, "clarify")
        self.assertTrue(any("kỳ thuế" in q for q in r.questions))
        self.assess.assert_not_called()

    def test_lookup_still_blocked_when_evidence_insufficient(self):
        self.assess.return_value = [EvidenceAssessment("s1", False, "missing_facts")]
        r = self.run_q(LOOKUPS[0], ResearchContext("2025"))
        self.assertEqual(r.status, "clarify")          # assessor vẫn là lưới an toàn
        self.generate.assert_not_called()

    def test_lookup_without_evidence_abstains(self):
        r = run_guarded_research(LOOKUPS[0], [], ResearchContext("2025"), assess=self.assess, generate=self.generate)
        self.assertEqual(r.status, "abstain")


if __name__ == "__main__":
    unittest.main()
