import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def build_report(snapshot_path: Path, issues_path: Path, raw_dir: Path | None, acceptance_path: Path | None) -> str:
    snap = json.loads(snapshot_path.read_text(encoding="utf-8"))
    issues = json.loads(issues_path.read_text(encoding="utf-8"))
    acceptance = json.loads(acceptance_path.read_text(encoding="utf-8")) if acceptance_path and acceptance_path.is_file() else {}

    summary = snap.get("summary", {})
    version = summary.get("snapshot_version", snapshot_path.stem)
    docs = snap.get("documents", [])
    legal_metadata = snap.get("legal_metadata", {})
    failed_docs = issues.get("failed_documents", [])
    seg_issues = issues.get("segment_issues", [])

    raw_pages_map = {}
    if raw_dir and raw_dir.is_dir():
        for f in sorted(raw_dir.glob("*.json")):
            try:
                raw_obj = json.loads(f.read_text(encoding="utf-8"))
                pages = raw_obj.get("ocr_pages") or raw_obj.get("pages") or []
                raw_pages_map[f.name] = len(pages)
            except Exception:
                pass

    total_ocr_pages = summary.get("source_pdf_pages") or sum(
        raw_pages_map.get(d.get("source_file", ""), d.get("total_pages") or 0)
        for d in docs
        if not legal_metadata.get(d.get("doc_code"), {}).get("source_review")
    )
    total_files = summary.get("total_files", len(docs) + len(failed_docs))
    formats = summary.get("input_files_by_format")
    input_label = (
        f"- Dữ liệu đầu vào: **{total_files}** tệp ({formats['ocr_json']} OCR JSON và {formats['gazette_txt']} TXT Công báo"
        + (f", {formats['signed_pdf_transcription']} bản chép PDF ký" if formats.get("signed_pdf_transcription") else "")
        + ")"
        if formats else f"- Tổng số file OCR đầu vào: **{total_files}**"
    )

    lines = [
        f"# Báo cáo độ phủ dữ liệu pháp luật — {version}",
        "",
        "## 1. Tổng quan snapshot",
        f"- Phiên bản snapshot: `{version}`",
        input_label,
        f"- Văn bản có trong snapshot: **{len(docs)}/{total_files}**",
        f"- Văn bản bị từ chối (không ép tạo đoạn khi thiếu đầu vào): **{len(failed_docs)}**",
        f"- Tổng số trang PDF/OCR nguồn: **{total_ocr_pages}**",
        f"- Tổng số đoạn pháp lý (`chunks`): **{sum(len(d.get('chunks', [])) for d in docs)}**",
        f"- Tổng số cảnh báo đoạn (`segment_issues`): **{len(seg_issues)}**",
        f"- Quan hệ văn bản được ghi nhận: **{sum(len(item.get('legal_relations', [])) for item in legal_metadata.values())}**",
        f"- Ghi nhận kỳ áp dụng hoặc chuyển tiếp: **{sum(len(item.get('applicability', [])) for item in legal_metadata.values())}**",
        *(
            [f"- Ngoại lệ ngày hiệu lực theo điều khoản: **{sum(len(item.get('effective_date_exceptions', [])) for item in legal_metadata.values())}**"]
            if "scrum75_missing_page_queue" in summary else []
        ),
        "",
        "## 2. Độ phủ văn bản / trang / điều khoản",
        "| File nguồn | Số hiệu (`doc_code`) | Loại | Sắc thuế | Trang bắt đầu đoạn đã ghi / Tổng trang PDF | Số đoạn | Số Điều | Ngày hiệu lực | Ngày hết hiệu lực toàn văn |",
        "| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
    ]

    undefined_meta_rows = []
    noise_hits = []

    for d in docs:
        src = d.get("source_file", "")
        code = d.get("doc_code", "")
        dtype = d.get("doc_type", "")
        taxes = ", ".join(d.get("tax_types") or [])
        chunks = d.get("chunks") or []

        pages_in_chunks = sorted({c.get("source_page") for c in chunks if c.get("source_page")})
        total_pages = raw_pages_map.get(src) or d.get("total_pages") or 0
        page_col = f"{len(pages_in_chunks)}/{total_pages}" if total_pages else str(len(pages_in_chunks))

        unique_articles = []
        for c in chunks:
            art = str(c.get("article_number") or "")
            if art and art not in unique_articles:
                unique_articles.append(art)

            text = c.get("content") or ""
            if "\ufeff" in text:
                noise_hits.append(f"{c.get('stable_id')}: BOM")
            for ln in text.splitlines():
                if re.match(r"^[ \t]*(?:[-–—][ \t]*)?\d{1,4}(?:[ \t]*[-–—])?[ \t]*$", ln):
                    noise_hits.append(f"{c.get('stable_id')}: stray_num={ln.strip()!r}")
                    break

        eff = (d.get("effective_date") or "")[:10] or "null"
        expiry = (d.get("expiry_date") or "")[:10] or "Chưa xác minh"
        lines.append(
            f"| {src} | `{code}` | {dtype} | {taxes} | {page_col} | {len(chunks)} | {len(unique_articles)} | {eff} | {expiry} |"
        )

        # Kiểm tra metadata chưa xác định / chờ duyệt
        missing = []
        if not d.get("issue_date"):
            missing.append("`issue_date` (null)")
        if not d.get("expiry_date"):
            missing.append("`expiry_date` (null)")
        if d.get("expert_review_status") != "APPROVED":
            missing.append(f"`expert_review_status={d.get('expert_review_status')}`")
        undefined_meta_rows.append(f"| `{code}` | {'; '.join(missing)} |")

    lines.extend(["", "## 3. Phần còn thiếu, giới hạn OCR và cảnh báo"])
    if failed_docs:
        lines.append("### 3.1. Văn bản chưa nạp được")
        for fd in failed_docs:
            lines.append(f"- **{fd.get('source_file')}**: {fd.get('error')}")
    else:
        lines.append(f"- **Văn bản lỗi (`failed_documents`):** 0. Đã tách đoạn cho {len(docs)} văn bản.")

    if seg_issues:
        counts = Counter(i.get("issue_type") for i in seg_issues)
        lines.append(f"- **Cảnh báo `segment_issues`:** {len(seg_issues)} ({dict(counts)})")
    else:
        lines.append("- **Cảnh báo `segment_issues`:** 0 (0 trùng `stable_id`, 0 nhảy số Điều, 0 OCR chưa xác nhận).")

    if "ocr_follow_up_flags" in summary:
        lines[-1] = f"- **Cảnh báo cấu trúc đoạn (`segment_issues`):** {len(seg_issues)}."
        lines.append(
            f"- Hàng đợi SCRUM-66 còn **{summary['ocr_follow_up_flags']}** tín hiệu đối chiếu OCR. "
            "Tín hiệu OCR tách riêng với lỗi cấu trúc và số trang đã gắn."
        )
    if "scrum75_missing_page_queue" in summary:
        missing_pages = summary["scrum75_missing_page_queue"]
        lines.append(
            f"- Hàng đợi SCRUM-75 có **{missing_pages['total']}** đoạn, "
            f"còn **{missing_pages['unmapped']}** đoạn chưa có trang bắt đầu. "
            "Xem phương pháp theo từng mã đoạn ở `page_mapping_v2.3.csv`."
        )
        lines.append(
            f"- SCRUM-75 còn **{summary['scrum75_ocr_review_pages']}** trang có cờ OCR "
            "ở Luật 108, Luật 149 và văn bản hợp nhất 112."
        )

    for code, metadata in legal_metadata.items():
        source_review = metadata.get("source_review")
        if source_review:
            methods = (
                f" Đối chiếu tự động bản OCR theo trang: **{source_review['automatically_mapped_pages']}** đoạn."
                if "automatically_mapped_pages" in source_review else ""
            )
            lines.append(
                f"- `{code}`: đã xác minh trang bắt đầu cho **{source_review['verified_chunk_pages']}** đoạn. "
                f"Còn **{source_review['unverified_chunk_pages']}** đoạn chưa có số trang PDF.{methods}"
            )

    lines.append(f"- **Kiểm tra rác OCR (BOM / số trang lạc):** {len(noise_hits)} lỗi phát hiện." + (f" Mẫu: {noise_hits[:5]}" if noise_hits else ""))

    if acceptance:
        hrev = acceptance.get("human_review_evidence", {})
        lines.extend([
            "- **Giới hạn phạm vi rà soát trang OCR (theo `package_acceptance_v1.2-scrum39.json`):**",
            f"  - Đã rà soát thủ công: **{hrev.get('representative_pages_accepted', 0)}** trang mẫu đại diện + **{hrev.get('additional_low_confidence_pages_accepted', 0)}** trang độ tin cậy thấp (`ND123_2020` trang 120, `ND70_2025` trang 56).",
            f"  - Chưa rà soát thủ công từng trang: **{hrev.get('pages_not_individually_reviewed', 0)}** trang còn lại.",
            "  - Các trang phụ lục/biểu mẫu không có đầu mục `Điều` vẫn có trong gói OCR nhưng không tạo thành đoạn điều luật (nên cột *Trang có đoạn* nhỏ hơn *Tổng trang OCR*).",
            "  - Bảng Mẫu `01/BK-ĐCTT` tại `ND70_2025` trang 56 đã xác nhận cấu trúc 28 cột, chưa chép tay giá trị ô ví dụ.",
        ])

    lines.extend([
        "",
        "## 4. Siêu dữ liệu chưa xác định / cần rà soát trước bản AI chính thức",
        "| Số hiệu (`doc_code`) | Trường chưa xác định / trạng thái chờ |",
        "| :--- | :--- |",
        *undefined_meta_rows,
        "",
        "- Giá trị `expiry_date = null` biểu thị chưa có mốc hết hiệu lực toàn văn được ghi nhận. Quan hệ theo điều khoản và ngoại lệ theo kỳ nằm trong `legal_metadata` khi có dữ liệu đối chiếu.",
        "- Quyền sử dụng dữ liệu và phạm vi áp dụng sản xuất (`rights and applicability review`) vẫn ở trạng thái chờ duyệt (`pending_rights_and_applicability_review`).",
        "",
    ])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Xuất báo cáo độ phủ dữ liệu pháp luật.")
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--issues", required=True)
    parser.add_argument("--raw-dir", default=None)
    parser.add_argument("--acceptance", default=None)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    report = build_report(
        Path(args.snapshot),
        Path(args.issues),
        Path(args.raw_dir) if args.raw_dir else None,
        Path(args.acceptance) if args.acceptance else None,
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report, encoding="utf-8")
    print(f"[OK] Đã xuất báo cáo tại: {out_path}\n")
    print(report)


if __name__ == "__main__":
    main()
