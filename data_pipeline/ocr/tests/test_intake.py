"""Test SCRUM-20: chọn trang đại diện, quy tắc chất lượng, lưu nguồn/hash, nạp kết quả đối chiếu thủ công."""
import csv
import hashlib
import json
from pathlib import Path

import fitz
import pytest
from PIL import Image, ImageDraw

from data_pipeline.ocr.intake import (OPERATOR, annotate, apply_review, assess, export_normalized,
                                      has_table_scan, run, select_pages)
from data_pipeline.ocr.review_unreviewed_pages import compare_text

BODY = "Dieu 1. Pham vi dieu chinh cua van ban nay quy dinh ve nguoi nop thue va can cu tinh thue. " * 4


def make_pdf(path, pages):
    doc = fitz.open()
    for i in range(pages):
        pg = doc.new_page(width=595, height=842)
        pg.insert_textbox(fitz.Rect(50, 60, 545, 780), f"Trang {i + 1}. " + BODY, fontsize=10)
    doc.save(str(path))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def setup(tmp_path, pages=3, wrong_hash=False):
    pdf_dir = tmp_path / "pdf"
    pdf_dir.mkdir()
    digest = make_pdf(pdf_dir / "DOC1.pdf", pages)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps([{
        "source_id": "DOC1", "legal_identifier": "01/2026/TEST", "official_url": "https://vanban.chinhphu.vn/x",
        "download_url": "https://datafiles.chinhphu.vn/x.pdf", "retrieved_at": "2026-11-12T00:00:00+00:00",
        "sha256": "0" * 64 if wrong_hash else digest}]), encoding="utf-8")
    return pdf_dir, manifest


def do_run(tmp_path, pdf_dir, manifest, **kw):
    kw.setdefault("min_pages", 20)
    out, ev = tmp_path / "out", tmp_path / "ev"
    out.mkdir(), ev.mkdir()
    summary = run(pdf_dir, manifest, out, ev, kw["min_pages"], kw.get("quota"), False, None)
    return summary, out, ev


# ---- chọn trang -------------------------------------------------------------
def test_select_pages_covers_table_scan_first_last_gold_and_quota():
    feats = [{"page": i, "scanned": True, "table": i == 8} for i in range(1, 16)]
    chosen = select_pages(feats, 7, forced=(4, 10))
    assert "trang_có_bảng" in chosen[8] and {1, 15, 4, 10} <= set(chosen) and len(chosen) >= 7
    assert chosen == select_pages(feats, 7, forced=(4, 10))      # xác định, tái lập được
    assert all("trang_scan" in chosen[p] for p in (1, 8))


def test_select_pages_small_documents():
    for n in (1, 2):
        feats = [{"page": i, "scanned": False, "table": False} for i in range(1, n + 1)]
        assert list(select_pages(feats, 7)) == list(range(1, n + 1))


# ---- quy tắc chất lượng ------------------------------------------------------
def ex(**kw):
    return {"text": "x" * 100, "conf": 95.0, "ink": 0.0, "error": None, "method": "tesseract_vie", **kw}


@pytest.mark.parametrize("kw,status", [
    ({}, "pending_human_review"),
    ({"conf": 75.0}, "pending_human_review"),
    ({"conf": 60.0}, "quarantined_low_confidence"),
    ({"text": "  "}, "quarantined_empty"),
    ({"text": "vốn tối thiểu 6,000 tỷ đồng " * 3}, "quarantined_suspect_numbers"),
    ({"ink": 0.4}, "quarantined_stamp_overlay"),
    ({"text": "abc \ufffd " * 10}, "quarantined_unicode"),
    ({"error": "RuntimeError: boom"}, "quarantined_error"),
])
def test_assess_status_rules(kw, status):
    assert assess(ex(**kw), table=False, last_page=False)[0] == status


def test_assess_flags():
    assert "confidence_70_80" in assess(ex(conf=75.0), table=False, last_page=False)[1]
    flags = assess(ex(), table=True, last_page=True)[1]
    assert "bảng_chưa_tái_dựng_cấu_trúc" in flags and "trang_cuối_chữ_ký" in flags


def test_table_detection_grid_vs_plain_text():
    grid = Image.new("L", (800, 1100), 255)
    d = ImageDraw.Draw(grid)
    for y in range(300, 700, 70):
        d.line([(100, y), (700, y)], fill=0, width=2)
    for x in range(100, 701, 150):
        d.line([(x, 300), (x, 650)], fill=0, width=2)
    assert has_table_scan(grid)
    plain = Image.new("L", (800, 1100), 255)
    ImageDraw.Draw(plain).line([(100, 100), (700, 100)], fill=0, width=2)   # chỉ một đường gạch chân
    assert not has_table_scan(plain)


# ---- lưu nguồn/hash/trang/phương pháp/trạng thái -----------------------------
def test_records_hold_provenance_hash_page_method_status(tmp_path):
    pdf_dir, manifest = setup(tmp_path, pages=3)
    summary, out, ev = do_run(tmp_path, pdf_dir, manifest)
    recs = json.loads((ev / "ocr_intake_pages.json").read_text("utf-8"))
    assert [r["pdf_page"] for r in recs] == [1, 2, 3]             # số trang PDF đếm từ 1
    for r in recs:
        assert r["sha256_verified"] and r["pdf_sha256"] == r["pdf_sha256_manifest"]
        assert r["official_url"].startswith("https://") and r["legal_identifier"] == "01/2026/TEST"
        assert r["extraction_method"] == "native_pdf" and r["quality_status"] == "pending_human_review"
        assert r["processed_by"] == OPERATOR == "Nguyen Gia Quy"
        assert "text" not in r                                     # bản commit không chứa toàn văn
        text = (out / "pages" / f"DOC1_p{r['pdf_page']:03d}.txt").read_text("utf-8").rstrip("\n")
        assert r["text_sha256"] == hashlib.sha256(text.encode()).hexdigest()
    assert summary["van_ban_thieu"] == [] and summary["trang_loi_can_xu_ly_lai"] == 0


def test_export_normalized_metadata_and_pages(tmp_path):
    pdf_dir, manifest = setup(tmp_path, pages=3)
    _, out, ev = do_run(tmp_path, pdf_dir, manifest)
    exported = tmp_path / "exported"
    result = export_normalized(ev / "ocr_intake_pages.json",
                               out / "pages", exported, manifest)
    assert result == {"documents": 1, "pages": 3}
    data = json.loads((exported / "DOC1.json").read_text("utf-8"))
    assert set(data) == {"metadata", "ocr_pages"}
    assert data["metadata"]["doc_code"] == "DOC1"
    assert data["metadata"]["effective_date"] is None
    assert [p["page"] for p in data["ocr_pages"]] == [1, 2, 3]


def test_hash_mismatch_quarantines_every_page(tmp_path):
    pdf_dir, manifest = setup(tmp_path, pages=3, wrong_hash=True)
    summary, _, ev = do_run(tmp_path, pdf_dir, manifest)
    recs = json.loads((ev / "ocr_intake_pages.json").read_text("utf-8"))
    assert {r["quality_status"] for r in recs} == {"quarantined_source_hash_mismatch"}
    assert not any(r["sha256_verified"] for r in recs) and summary["trang_loi_can_xu_ly_lai"] == 3
    queue = json.loads((ev / "ocr_intake_retry_queue.json").read_text("utf-8"))
    assert len(queue) == 3


def test_min_pages_quota_and_coverage_reporting(tmp_path):
    pdf_dir, manifest = setup(tmp_path, pages=25)
    summary, _, _ = do_run(tmp_path, pdf_dir, manifest, min_pages=20)
    assert summary["tong_trang_da_xu_ly"] >= 20 and summary["dat_toi_thieu_trang"]
    assert summary["dat_du_10_van_ban"] is False                   # mới 1 văn bản: phải nói rõ là chưa đủ


def test_scrum58_review_queue_tracks_verified_sources():
    repo_root = Path(__file__).resolve().parents[3]
    queue_path = repo_root / "data_pipeline" / "evidence" / "scrum58_review_queue_v1.csv"
    review_path = repo_root / "data_pipeline" / "evidence" / "scrum48_page_review_v1.csv"
    rows = list(csv.DictReader(queue_path.open(encoding="utf-8")))
    reviews = {
        (row["source_id"], int(row["pdf_page"])): row
        for row in csv.DictReader(review_path.open(encoding="utf-8"))
    }

    assert len(rows) == 10
    assert {row["question_id"] for row in rows} == {"Q1", "Q2", "Q3"}
    for row in rows:
        assert row["review_status"] == "verified"
        assert row["stable_id"].startswith(("48/2024/QH15::", "109/2025/QH15::"))
        page = int(row["source_page"])
        review = reviews[(row["document"], page)]
        document_path = (
            repo_root / "data_pipeline" / "evidence" / "scrum39_handoff_v1.1"
            / "documents" / f"{row['document']}.json"
        )
        document = json.loads(document_path.read_text(encoding="utf-8"))
        page_record = next(item for item in document["ocr_pages"] if item["page"] == page)
        assert page_record["quality_status"] == "verified_ok"
        assert page_record["manual_review"]["result"] == "ok"
        current_hash = hashlib.sha256(page_record["text"].encode("utf-8")).hexdigest()
        assert current_hash == review["current_text_sha256"]

    corrected_page = json.loads(
        (repo_root / "data_pipeline" / "evidence" / "scrum39_handoff_v1.1"
         / "documents" / "LUAT109_2025.json").read_text(encoding="utf-8")
    )
    page_15_text = next(page["text"] for page in corrected_page["ocr_pages"] if page["page"] == 15)
    assert "kỳ tính thuế năm 2026" in page_15_text
    assert "kỳ tính thuê năm 2026" not in page_15_text

    sample_path = (
        repo_root / "data_pipeline" / "evidence" / "scrum39_handoff_v1.1"
        / "review_v1.1_44_pages.csv"
    )
    low_confidence_path = (
        repo_root / "data_pipeline" / "evidence" / "scrum39_handoff_v1.1"
        / "review_low_confidence" / "review.csv"
    )
    sample_pages = {
        (row["source_id"], int(row["pdf_page"]))
        for row in csv.DictReader(sample_path.open(encoding="utf-8-sig"))
    }
    low_confidence_pages = {
        (row["source_id"], int(row["pdf_page"]))
        for row in csv.DictReader(low_confidence_path.open(encoding="utf-8-sig"))
    }
    follow_up_pages = {
        (row["source_id"], int(row["pdf_page"]))
        for row in reviews.values()
    }
    reviewed_pages = sample_pages | low_confidence_pages | follow_up_pages
    assert len(reviewed_pages) == 52
    assert 571 - len(reviewed_pages) == 519
    automated_path = (
        repo_root / "data_pipeline" / "evidence" / "scrum58_automated_ocr_recheck_v1.csv"
    )
    automated_rows = list(csv.DictReader(automated_path.open(encoding="utf-8")))
    assert len(automated_rows) == 519
    assert all(row["assigned_reviewer"] == "Nguyen Gia Quy" for row in automated_rows)
    pending_count = 0
    for path in (repo_root / "data_pipeline" / "evidence" / "scrum39_handoff_v1.1"
                 / "documents").glob("*.json"):
        document = json.loads(path.read_text(encoding="utf-8"))
        for page in document["ocr_pages"]:
            if page["quality_status"] == "pending_human_review":
                pending_count += 1
                assert page["manual_review"]["status"] == "pending"
                assert page["manual_review"]["assigned_to"] == "Nguyen Gia Quy"
    assert pending_count == 519


def test_second_pass_ocr_flags_numeric_differences():
    assert compare_text("Thuế suất 0% năm 2026.", "Thuế suất 0% năm 2026", 95)["status"] == "match"
    result = compare_text("Thuế suất 0% năm 2026", "Thuế suất 5% năm 2026", 95)
    assert result["status"] == "difference"
    assert not result["numbers_match"]


def test_scrum58_visual_corrections_keep_pages_pending():
    repo_root = Path(__file__).resolve().parents[3]
    corrected_pages = {
        ("LUAT67_2025", 7): (
            ("Các khoản chi được trừ", "b6) Khoản chi", "bất khả kháng"),
            ("Các khoản chỉ được trừ", "bó) Khoản chi"),
        ),
        ("TT26_2015", 2): (
            ("Sửa đổi, bổ sung", "nhập khẩu", "bồ tạt"),
            ("Sửa đỗi", "nhập khâu"),
        ),
        ("TT111_2013", 34): (
            ("đối với cá nhân", "9 triệu đồng/tháng, 108 triệu đồng/năm",
             "3,6 triệu đồng/tháng", "15/11/2014"),
            ("đối voi cá nhân", "15/1 1/2014"),
        ),
        ("ND123_2020", 13): (
            ("phần mềm tính tiền", "khách hàng", "cuối ngày cơ sở y tế",
             "ĐƠN BÁN TÀI SẢN CÔNG"),
            ("phần mêm", "khách hang", "cuối gầy"),
        ),
        ("ND123_2020", 113): (
            ("7 = 4 x 5", "8 = 7 x 6", "9 = 7 + 8"),
            ("HOA DON GIA TRI GIA TANG",),
        ),
    }

    for (document_name, page_number), (expected, obsolete) in corrected_pages.items():
        path = (
            repo_root / "data_pipeline" / "evidence" / "scrum39_handoff_v1.1"
            / "documents" / f"{document_name}.json"
        )
        document = json.loads(path.read_text(encoding="utf-8"))
        page = next(item for item in document["ocr_pages"] if item["page"] == page_number)
        for phrase in expected:
            assert phrase in page["text"]
        for phrase in obsolete:
            assert phrase not in page["text"]
        assert page["quality_status"] == "pending_human_review"
        assert page["manual_review"] == {
            "status": "pending",
            "assigned_to": "Nguyen Gia Quy",
            "result": None,
        }

    recheck_path = (
        repo_root / "data_pipeline" / "evidence" / "scrum58_automated_ocr_recheck_v1.csv"
    )
    recheck_rows = {
        (row["source_id"], int(row["pdf_page"])): row
        for row in csv.DictReader(recheck_path.open(encoding="utf-8"))
    }
    expected_differences = set(corrected_pages)
    assert {
        key for key, row in recheck_rows.items()
        if row["crosscheck_status"] == "difference"
    } == expected_differences
    for document_name, page_number in expected_differences:
        path = (
            repo_root / "data_pipeline" / "evidence" / "scrum39_handoff_v1.1"
            / "documents" / f"{document_name}.json"
        )
        document = json.loads(path.read_text(encoding="utf-8"))
        page = next(item for item in document["ocr_pages"] if item["page"] == page_number)
        assert recheck_rows[(document_name, page_number)]["original_text_sha256"] == (
            hashlib.sha256(page["text"].encode("utf-8")).hexdigest()
        )


# ---- đối chiếu thủ công ------------------------------------------------------
def test_apply_review_roundtrip(tmp_path):
    pdf_dir, manifest = setup(tmp_path, pages=3)
    _, out, ev = do_run(tmp_path, pdf_dir, manifest)
    sheet = out / "ocr_intake_manual_review.csv"
    rows = list(csv.DictReader(open(sheet, encoding="utf-8-sig")))
    assert rows[0]["nguoi_doi_chieu"] == OPERATOR and rows[0]["thoi_diem_doi_chieu"] == "" and rows[0]["ket_qua"] == ""
    rows[0]["ket_qua"] = "ok"
    rows[0]["nguoi_doi_chieu"] = "Reviewer Test"
    rows[1].update(ket_qua="loi", nguoi_doi_chieu="Reviewer Test",
                   loai_loi="rơi_dấu_thanh", ghi_chu="thuế→thuê")
    with open(sheet, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys())
        w.writeheader(), w.writerows(rows)
    summary = apply_review(out / "intake_pages.json", sheet, out, ev, manifest)
    reviewed = json.loads((ev / "ocr_intake_pages.json").read_text("utf-8"))
    st = {r["pdf_page"]: r["quality_status"] for r in reviewed}
    assert st == {1: "verified_ok", 2: "rejected_manual", 3: "pending_human_review"}
    assert reviewed[0]["manual_review"]["reviewed_by"] == "Reviewer Test"
    assert reviewed[0]["manual_review"]["reviewed_at"]
    assert reviewed[0]["manual_review"]["result"] == "ok"
    queue = json.loads((ev / "ocr_intake_retry_queue.json").read_text("utf-8"))
    assert [q["pdf_page"] for q in queue] == [2] and queue[0]["manual_notes"] == "thuế→thuê"
    assert summary["trang_loi_can_xu_ly_lai"] == 1 and summary["trang_moi_van_ban"] == 20


def test_apply_review_requires_reviewer(tmp_path):
    pdf_dir, manifest = setup(tmp_path, pages=2)
    _, out, ev = do_run(tmp_path, pdf_dir, manifest)
    sheet = out / "ocr_intake_manual_review.csv"
    rows = list(csv.DictReader(open(sheet, encoding="utf-8-sig")))
    rows[0]["ket_qua"] = "ok"
    rows[0]["nguoi_doi_chieu"] = ""
    with open(sheet, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys())
        w.writeheader(), w.writerows(rows)
    with pytest.raises(ValueError, match="nguoi_doi_chieu"):
        apply_review(out / "intake_pages.json", sheet, out, ev, manifest)


def test_apply_review_cannot_verify_hash_mismatch(tmp_path):
    pdf_dir, manifest = setup(tmp_path, pages=2, wrong_hash=True)
    _, out, ev = do_run(tmp_path, pdf_dir, manifest)
    sheet = out / "ocr_intake_manual_review.csv"
    rows = list(csv.DictReader(open(sheet, encoding="utf-8-sig")))
    rows[0].update(ket_qua="ok", nguoi_doi_chieu="Reviewer Test")
    with open(sheet, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys())
        w.writeheader(), w.writerows(rows)
    with pytest.raises(ValueError, match="sai hash manifest"):
        apply_review(out / "intake_pages.json", sheet, out, ev, manifest)


def test_apply_review_rejects_invalid_value(tmp_path):
    pdf_dir, manifest = setup(tmp_path, pages=2)
    _, out, ev = do_run(tmp_path, pdf_dir, manifest)
    sheet = out / "ocr_intake_manual_review.csv"
    rows = list(csv.DictReader(open(sheet, encoding="utf-8-sig")))
    rows[0]["ket_qua"] = "tạm ổn"
    rows[0]["nguoi_doi_chieu"] = "Reviewer Test"
    with open(sheet, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys())
        w.writeheader(), w.writerows(rows)
    with pytest.raises(ValueError):
        apply_review(out / "intake_pages.json", sheet, out, ev, manifest)


def test_annotate_keeps_status_and_labels_note_as_ai_preliminary(tmp_path):
    pdf_dir, manifest = setup(tmp_path, pages=3)
    _, out, ev = do_run(tmp_path, pdf_dir, manifest)
    notes = tmp_path / "notes.json"
    notes.write_text(json.dumps({"_ghi_chu": "bỏ qua", "DOC1:2": "đúng số liệu, sai dấu 1 chỗ"}), encoding="utf-8")
    summary = annotate(out / "intake_pages.json", notes, out, ev, manifest)
    recs = {r["pdf_page"]: r for r in json.loads((ev / "ocr_intake_pages.json").read_text("utf-8"))}
    assert recs[2]["quality_status"] == "pending_human_review"          # nhận xét AI không đổi trạng thái
    assert "KHÔNG phải đối chiếu thủ công" in recs[2]["preliminary_check"]["by"]
    assert summary["trang_moi_van_ban"] == 20
    assert recs[2]["manual_review"]["result"] is None and "preliminary_check" not in recs[1]
    rows = list(csv.DictReader(open(ev / "ocr_intake_manual_review.csv", encoding="utf-8-sig")))
    assert rows[1]["nhan_xet_so_bo_AI"] == "đúng số liệu, sai dấu 1 chỗ" and rows[1]["ket_qua"] == ""
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"DOC1:99": "x"}), encoding="utf-8")
    with pytest.raises(KeyError):
        annotate(out / "intake_pages.json", bad, out, ev, manifest)


def test_table_page_with_corrupt_number_cells_is_quarantined():
    from data_pipeline.ocr.intake import corrupt_number_tokens
    bad = "Tháng 1/2014 ọ 300 280 s0 20\nTháng 4/2014 3ô 350 410 ø0 18\nTháng 7/2014 350 250 260 T0 -340\nTháng 9 s0 350 s0 T0"
    assert len(corrupt_number_tokens(bad)) >= 5
    assert assess(ex(text=bad, conf=90.0), table=True, last_page=False)[0] == "quarantined_table_numbers"
    # cùng văn bản nhưng không phải trang bảng thì không bị cách ly vì lý do này
    assert assess(ex(text=bad, conf=90.0), table=False, last_page=False)[0] == "pending_human_review"


def test_list_markers_are_not_corrupt_numbers():
    from data_pipeline.ocr.intake import corrupt_number_tokens
    assert corrupt_number_tokens("a) b.2) c2) d) 1) Điều 5. 1.000.000 đồng") == []
