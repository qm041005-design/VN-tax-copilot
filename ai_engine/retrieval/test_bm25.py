import unittest

from unicodedata import normalize

from ai_engine.retrieval.bm25 import BM25Retriever, query_references


class TestBM25Retriever(unittest.TestCase):
    def setUp(self):
        self.retriever = BM25Retriever([
            dict(passage_id=1, legal_identifier="01/2099/NĐ-CP",
                 text="Hoàn thuế GTGT cho hàng xuất khẩu"),
            dict(passage_id=2, legal_identifier="02/2099/NĐ-CP",
                 text="Hồ sơ đề nghị hoàn thuế GTGT"),
            dict(passage_id=3, legal_identifier="03/2099/TT-BTC",
                 text="Đăng ký sử dụng hóa đơn điện tử"),
        ])

    def test_document_number(self):
        hits = self.retriever.search("02/2099/nđ-cp")
        self.assertEqual([hit["passage_id"] for hit in hits], [2])

    def test_keyword(self):
        hits = self.retriever.search("hóa đơn điện tử")
        self.assertEqual([hit["passage_id"] for hit in hits], [3])

    def test_no_match(self):
        self.assertEqual(self.retriever.search("thuật toán"), [])

    def test_spaced_ascii_identifier_finds_own_metadata_before_cross_references(self):
        passages = [
            dict(passage_id=index, legal_identifier="88/2099/NĐ-CP",
                 text="99 2099 ND CP nội dung nhắc đến văn bản khác") for index in range(1, 15)
        ] + [dict(passage_id=99, legal_identifier="99/2099/NĐ-CP", text="Quy định mẫu để thử tìm kiếm")]
        query = "99 / 2099 / ND - CP"
        self.assertNotIn(99, [hit["passage_id"] for hit in BM25Retriever(passages, use_legal_references=False).search(query)])
        self.assertEqual(BM25Retriever(passages).search(query)[0]["passage_id"], 99)

    def test_structured_anchor_beats_mentions_of_another_article(self):
        passages = [
            dict(passage_id=index, legal_identifier="99/2099/NĐ-CP", article_number=str(index),
                 clause_number="2", point_letter="a", text="Tham chiếu Điều 12b Khoản 1a Điểm đ")
            for index in range(1, 15)
        ] + [dict(passage_id=99, legal_identifier="99/2099/NĐ-CP", article_number="12b",
                  clause_number="1a", point_letter="đ", text="Nội dung tại vị trí cần tìm")]
        passages += [dict(passage_id=100 + index, legal_identifier="77/2099/NĐ-CP",
                          text="Chủ đề khác không chứa tham chiếu cần tìm") for index in range(30)]
        query = normalize("NFD", "Điểm đ Khoản 1a Điều 12b 99/2099/NĐ-CP")
        old = BM25Retriever(passages, use_legal_references=False).search(query)
        new = BM25Retriever(passages).search(query)
        self.assertNotIn(99, [hit["passage_id"] for hit in old])
        self.assertEqual(new[0]["passage_id"], 99)
        self.assertEqual("Nội dung tại vị trí cần tìm", new[0]["text"])

    def test_plain_keywords_keep_the_lexical_order_and_scores(self):
        passages = self.retriever.passages
        self.assertEqual(self.retriever.search("hóa đơn điện tử"),
                         BM25Retriever(passages, use_legal_references=False).search("hóa đơn điện tử"))

    def test_multiple_references_do_not_bind_one_article_to_both_documents(self):
        _, anchors = query_references("So sánh Điều 2 của 48/2024/QH15 và 67/2025/QH15")
        self.assertEqual(anchors, {})
        _, anchors = query_references("Khoản 1 Điều 1 và Điều 2 của 48/2024/QH15")
        self.assertEqual(anchors, {})

    def test_identifier_without_year_and_article_match_stay_on_the_cited_document(self):
        retriever = BM25Retriever([
            dict(passage_id=1, legal_identifier="12/TCT-CS", article_number="2", text="nội dung mẫu"),
            dict(passage_id=2, legal_identifier="13/TCT-CS", article_number="2", text="nội dung khác"),
        ])
        hits = retriever.search("Điều 2 12 / TCT - CS")
        self.assertEqual([hit["passage_id"] for hit in hits], [1])

    def test_clause_and_point_do_not_boost_a_passage_from_the_wrong_article(self):
        retriever = BM25Retriever([
            dict(passage_id=1, article_number="2", clause_number="1", point_letter="đ", text="mẫu"),
            dict(passage_id=2, article_number="3", clause_number="1", point_letter="đ", text="mẫu"),
            dict(passage_id=3, article_number="3", clause_number="2", point_letter="a", text="mẫu"),
        ])
        self.assertEqual([hit["passage_id"] for hit in retriever.search("Điểm đ Khoản 1 Điều 3")], [2])

    def test_point_d_and_vietnamese_point_dd_remain_distinct(self):
        passages = [dict(passage_id=letter, legal_identifier="99/2099/NĐ-CP", article_number="1",
                         clause_number="1", point_letter=letter, text="Nội dung mẫu giống nhau")
                    for letter in ("d", "đ")]
        self.assertEqual(BM25Retriever(passages).search("Điểm đ Khoản 1 Điều 1")[0]["passage_id"], "đ")

    def test_point_lists_match_only_the_requested_parent(self):
        passages = [
            dict(passage_id=i, article_number=article, clause_number=clause, point_letter=point,
                 text="Nội dung mẫu")
            for i, (article, clause, point) in enumerate([
                ("7", "3", "b"), ("12b", "4", "c"), ("12b", "3", "a"),
                ("12b", "3", "b"), ("12b", "3", "c"),
            ])
        ]
        retriever = BM25Retriever(passages)
        for points in ("điểm b và c", "điểm b và điểm c", "điểm b, c"):
            with self.subTest(points=points):
                hits = retriever.search(f"{points} khoản 3 Điều 12b")
                self.assertEqual([hit["passage_id"] for hit in hits], [3, 4])

    def test_recommend_limit_distinguishes_targeted_and_broad_queries(self):
        from ai_engine.retrieval.bm25 import recommend_limit

        self.assertEqual(
            recommend_limit("Các nhóm hàng hóa tại điểm a khoản 1 Điều 9 Luật 48/2024/QH15 là những nhóm nào?"),
            5,
        )
        self.assertEqual(
            recommend_limit("Phân biệt điểm b và điểm c khoản 2 Điều 11 Luật 67/2025/QH15."),
            5,
        )
        self.assertEqual(
            recommend_limit("Khoản nào của Điều 14 nhắc cả thời điểm hợp đồng có hiệu lực và thời điểm đăng ký đất?"),
            5,
        )
        self.assertEqual(
            recommend_limit("Doanh nghiệp mua nguyên liệu cần kiểm tra những điều kiện nào để khấu trừ thuế GTGT đầu vào?"),
            10,
        )
        self.assertEqual(
            recommend_limit("Định vị riêng khoản về thuế suất và khoản về phần giá trị giải thưởng tại Điều 15."),
            10,
        )

    def test_missing_cited_document_falls_back_to_structural_anchors(self):
        retriever = BM25Retriever([
            dict(passage_id="vat-d9-k1-pa", legal_identifier="48/2024/QH15",
                 article_number="9", clause_number="1", point_letter="a", hierarchy_level=1,
                 text="Mức thuế suất 0% áp dụng đối với hàng hóa, dịch vụ xuất khẩu."),
            dict(passage_id="vat-d5-k1", legal_identifier="48/2024/QH15",
                 article_number="5", clause_number="1", point_letter="", hierarchy_level=1,
                 text="Hàng hóa không chịu thuế giá trị gia tăng theo Luật Thuế GTGT sửa đổi."),
        ])
        hits = retriever.search(
            "Liệt kê các nhóm hàng hóa tại điểm a khoản 1 Điều 9 Luật Thuế GTGT theo Luật 90/2025/QH15 sửa đổi.",
            limit=5,
        )
        self.assertEqual(hits[0]["passage_id"], "vat-d9-k1-pa")

    def test_condition_coverage_interleaves_clauses_with_primary_condition_first(self):
        passages = [
            dict(passage_id="c-1", legal_identifier="26/2015/TT-BTC", article_number="1",
                 clause_number="12", point_letter="a", hierarchy_level=3,
                 text="Điều kiện khấu trừ thuế GTGT đầu vào khi mua nguyên liệu hóa đơn thanh toán."),
            dict(passage_id="l-k1-a", legal_identifier="48/2024/QH15", article_number="14",
                 clause_number="1", point_letter="a", hierarchy_level=1,
                 text="Nguyên tắc khấu trừ thuế GTGT đầu vào của hàng hóa dịch vụ."),
            dict(passage_id="l-k2-a", legal_identifier="48/2024/QH15", article_number="14",
                 clause_number="2", point_letter="a", hierarchy_level=1,
                 text="Điều kiện khấu trừ thuế GTGT đầu vào: có hóa đơn giá trị gia tăng."),
            dict(passage_id="l-k2-b", legal_identifier="48/2024/QH15", article_number="14",
                 clause_number="2", point_letter="b", hierarchy_level=1,
                 text="Điều kiện khấu trừ thuế GTGT đầu vào: có chứng từ thanh toán không dùng tiền mặt."),
            dict(passage_id="l-k2-c", legal_identifier="48/2024/QH15", article_number="14",
                 clause_number="2", point_letter="c", hierarchy_level=1,
                 text="Điều kiện khấu trừ thuế GTGT đầu vào đối với hàng hóa xuất khẩu."),
            dict(passage_id="l-k3", legal_identifier="48/2024/QH15", article_number="14",
                 clause_number="3", point_letter="", hierarchy_level=1,
                 text="Cơ sở kinh doanh không đáp ứng quy định về khấu trừ thuế tại khoản 1 và khoản 2."),
            dict(passage_id="l-k4", legal_identifier="48/2024/QH15", article_number="14",
                 clause_number="4", point_letter="", hierarchy_level=1,
                 text="Chính phủ quy định chi tiết Điều này."),
        ]
        retriever = BM25Retriever(passages)
        top5 = [hit["passage_id"] for hit in retriever.search(
            "Doanh nghiệp mua nguyên liệu cần kiểm tra những điều kiện nào để được khấu trừ thuế GTGT đầu vào?",
            limit=5,
        )]
        self.assertEqual(top5, ["l-k2-a", "l-k1-a", "l-k3", "l-k4", "l-k2-b"])
