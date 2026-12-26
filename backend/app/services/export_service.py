"""Export structured research drafts to DOCX bytes without writing user paths."""
import csv
import io
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timedelta, timezone
from io import BytesIO
from urllib.parse import urlparse

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.shared import Cm, Pt, RGBColor
from docx.opc.constants import RELATIONSHIP_TYPE

from ai_engine.synthesis.prompt_templates import SECTION_LABELS


def _text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Expected nonempty text')
    if any(ord(c) < 32 and c not in '\n\r\t' for c in value):
        raise ValueError('XML control characters are not allowed')
    return value


FONT = 'Times New Roman'  # thể thức văn bản theo Nghị định 30/2020/NĐ-CP; đen trắng, in ra vẫn rõ
ROMAN = ('I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X')
LIMITS = (
    'Tài liệu do hệ thống VN Tax Copilot hỗ trợ soạn thảo từ các văn bản pháp luật trong kho dữ liệu của hệ thống, '
    'chỉ dựa trên câu hỏi và tình tiết được cung cấp tại thời điểm tra cứu.',
    'Ý kiến chỉ được sử dụng khi đã được chuyên gia thuế thẩm định và phê duyệt đúng phiên bản này. '
    'Việc phê duyệt không thay thế việc khai thuế, nộp thuế, xuất hóa đơn hoặc tư vấn chính thức cho khách hàng.',
    'Khi tình tiết hoặc quy định pháp luật thay đổi, ý kiến này phải được thẩm định lại.',
)


def _line(doc, label, value):
    """Đoạn 'Nhãn: giá trị' với nhãn in đậm; text đoạn văn giữ nguyên 'Nhãn: giá trị'."""
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.add_run(f'{label}: ').bold = True
    p.add_run(value)
    return p


def _border(p, sides=('top', 'left', 'bottom', 'right')):
    """Kẻ viền đen quanh đoạn (ô trạng thái) hoặc một cạnh (đường phân cách)."""
    pbdr = OxmlElement('w:pBdr')
    for side in sides:
        el = OxmlElement(f'w:{side}')
        for key, val in (('w:val', 'single'), ('w:sz', '8'), ('w:space', '4'), ('w:color', '000000')):
            el.set(qn(key), val)
        pbdr.append(el)
    p._p.get_or_add_pPr().append(pbdr)


def _field(p, code):
    """Trường tự cập nhật của Word (số trang)."""
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), code)
    run = OxmlElement('w:r')
    text = OxmlElement('w:t')
    text.text = '1'
    run.append(text)
    fld.append(run)
    p._p.append(fld)


def _no_borders(table):
    borders = OxmlElement('w:tblBorders')
    for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        el = OxmlElement(f'w:{side}')
        el.set(qn('w:val'), 'nil')
        borders.append(el)
    table._tbl.tblPr.append(borders)


REVIEW_BANNERS = {
    'approved': ('ĐÃ ĐƯỢC CHUYÊN GIA PHÊ DUYỆT', 'Đã được chuyên gia thẩm định', 'Nhận xét'),
    'rejected': ('ĐÃ BỊ TỪ CHỐI - KHÔNG DÙNG LÀM CĂN CỨ', 'Chuyên gia đã từ chối bản nháp này', 'Lý do từ chối'),
    'superseded': ('ĐÃ CÓ PHIÊN BẢN MỚI THAY THẾ - KHÔNG DÙNG BẢN NÀY', 'Bản này đã được thay bằng phiên bản mới', 'Nhận xét'),
}


def export_research_docx(result, sources, *, title='Ý kiến nghiên cứu thuế', matter_id='', info=(), review=None):
    """Return a draft DOCX. sources maps passage_id to trusted citation metadata.

    info: (nhãn, giá trị) in đầu báo cáo (câu hỏi, hồ sơ, kỳ thuế...). review: trạng thái thẩm định
    lấy từ DB của backend {'status', 'by', 'at', 'note'}; chỉ approved/rejected đổi nhãn "dự thảo".

    Required source fields: document_number, article, source_url. Optional:
    clause, point, version_note, source_page. Authorization and legal support verification
    belong to upstream services; this function verifies structural references.
    It never accepts an LLM-provided approval status.
    """
    if not isinstance(result, dict) or result.get('status') not in {'draft', 'clarify', 'abstain'}:
        raise ValueError('Unsupported research status')
    sections = result.get('sections')
    if not isinstance(sections, dict) or set(sections) != set(SECTION_LABELS):
        raise ValueError('Exactly six research sections are required')
    if not isinstance(sources, dict):
        raise ValueError('sources must map passage IDs to metadata')
    for field in ('warnings', 'clarification_questions'):
        if not isinstance(result.get(field), list):
            raise ValueError(f'{field} must be a list')
        for value in result[field]:
            _text(value)
    if result['status'] == 'clarify' and not result['clarification_questions']:
        raise ValueError('Clarification questions are required')
    used = []
    for key, items in sections.items():
        if not isinstance(items, list):
            raise ValueError('Section must contain a list')
        if result['status'] == 'draft' and key in ('authority', 'analysis') and not items:
            raise ValueError('Draft requires authority and analysis')
        for item in items:
            if not isinstance(item, dict):
                raise ValueError('Section item must be an object')
            _text(item.get('text'))
            refs = item.get('citation_ids')
            if not isinstance(refs, list) or any(not isinstance(r, str) for r in refs):
                raise ValueError('citation_ids must be a list of strings')
            if result['status'] == 'draft' and key in ('authority', 'analysis') and not refs:
                raise ValueError('Authority and analysis items require citations')
            for ref in refs:
                if ref not in sources:
                    raise ValueError(f'Unknown citation: {ref}')
                if ref not in used:
                    used.append(ref)
    for ref in used:
        source = sources[ref]
        if not isinstance(source, dict):
            raise ValueError('Invalid source metadata')
        for key in ('document_number', 'article', 'source_url'):
            _text(source.get(key))
        url = urlparse(source['source_url'])
        if url.scheme not in ('https', 'http') or not url.hostname or url.username or url.password:
            raise ValueError('Citation requires an HTTP(S) source URL')
        for key in ('clause', 'point', 'version_note'):
            if source.get(key):
                _text(source[key])
        page = source.get('source_page')
        if page is not None and (type(page) is not int or page < 1):
            raise ValueError('source_page must be a positive PDF page number')
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.top_margin = section.bottom_margin = Cm(2)
    section.left_margin, section.right_margin = Cm(3), Cm(2)
    width = Cm(16)
    for name, size in (('Normal', 13), ('Title', 14), ('Heading 1', 13)):
        style = doc.styles[name]
        style.font.name, style.font.size = FONT, Pt(size)
        style.font.color.rgb = RGBColor(0, 0, 0)
        for attr in ('w:asciiTheme', 'w:hAnsiTheme', 'w:cstheme'):  # font theo theme của Word được ưu tiên hơn tên font
            style.element.rPr.rFonts.attrib.pop(qn(attr), None)
        style.element.rPr.rFonts.set(qn('w:cs'), FONT)
    normal = doc.styles['Normal'].paragraph_format
    normal.space_after, normal.line_spacing, normal.alignment = Pt(6), 1.15, WD_ALIGN_PARAGRAPH.JUSTIFY
    title_style = doc.styles['Title']
    title_style.font.bold, title_style.font.all_caps = True, True
    title_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_style.paragraph_format.space_after = Pt(6)
    title_style.element.pPr.remove_all('w:pBdr')  # Title mặc định có gạch dưới màu
    heading = doc.styles['Heading 1']
    heading.font.bold, heading.font.all_caps = True, True
    heading.paragraph_format.space_before, heading.paragraph_format.space_after = Pt(12), Pt(6)
    heading.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    status = (review or {}).get('status')
    banner = REVIEW_BANNERS.get(status)
    head = section.header.paragraphs[0]
    doc.styles['Header'].paragraph_format.tab_stops.clear_all()  # bỏ tab giữa mặc định của Word
    head.paragraph_format.tab_stops.add_tab_stop(width, WD_TAB_ALIGNMENT.RIGHT)
    head.add_run('THTax – Ý kiến nghiên cứu thuế\tTrang ').italic = True
    _field(head, 'PAGE')
    for run in head.runs:
        run.font.size = Pt(10)
    foot = section.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    foot.add_run(banner[1] if banner else 'Dự thảo nghiên cứu - Chờ chuyên gia thẩm định').font.size = Pt(10)
    note = section.footer.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = note.add_run('Lưu hành nội bộ – không gửi khách hàng khi chưa được phê duyệt')
    run.font.size, run.italic = Pt(10), True

    doc.add_paragraph(_text(title), style='Title')
    stamp = doc.add_paragraph()
    stamp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    stamp.paragraph_format.space_before, stamp.paragraph_format.space_after = Pt(6), Pt(12)
    run = stamp.add_run(banner[0] if banner else 'DỰ THẢO - CHƯA ĐƯỢC CHUYÊN GIA PHÊ DUYỆT')
    run.bold, run.font.size = True, Pt(12)
    _border(stamp)
    if banner and review.get('by'):  # bản bị thay thế khi chưa ai duyệt thì không có người thẩm định
        _line(doc, 'Người thẩm định', f"{_text(review['by'])} - lúc {_text(review['at'])}")
        if review.get('note'):
            _line(doc, banner[2], _text(review['note']))
    statuses = {'draft': 'Bản nháp có trích dẫn nguồn', 'clarify': 'Cần bổ sung thông tin', 'abstain': 'Chưa đủ căn cứ kết luận'}
    _line(doc, 'Kết quả', statuses[result['status']])
    if matter_id:
        _line(doc, 'Hồ sơ', _text(matter_id))
    for label, value in info:
        _line(doc, _text(label), _text(value))
    exported = datetime.now(timezone(timedelta(hours=7))).strftime('%d/%m/%Y %H:%M')
    _border(_line(doc, 'Ngày xuất', f'{exported} (giờ Việt Nam)'), ('bottom',))

    numbers = {ref: i + 1 for i, ref in enumerate(used)}
    n = 0
    for key, label in SECTION_LABELS.items():
        if not sections[key] and result['status'] != 'draft':
            continue  # hỏi lại / từ chối: phần trống là cố ý, không in 6 dòng "chưa có nội dung"
        doc.add_heading(f'{ROMAN[n]}. {label}', 1)
        n += 1
        for item in sections[key]:
            suffix = ''.join(f'[{numbers[r]}]' for r in item['citation_ids'])
            doc.add_paragraph(item['text'] + (' ' + suffix if suffix else ''))
        if not sections[key]:
            doc.add_paragraph('Chưa có nội dung.')
    for key, label in [('clarification_questions', 'Thông tin cần làm rõ'), ('warnings', 'Lưu ý nghiên cứu')]:
        values = [v for v in result[key] if not re.fullmatch(r'[a-z0-9_]+', v)]  # bỏ mã lý do kỹ thuật (missing_context...)
        if values:
            doc.add_heading(f'{ROMAN[n]}. {label}', 1)
            n += 1
            for value in values:
                doc.add_paragraph(value, style='List Bullet')

    if used:
        doc.add_heading(f'{ROMAN[n]}. Danh mục nguồn trích dẫn', 1)
        n += 1
        table = doc.add_table(rows=1, cols=4)
        table.style, table.autofit = 'Table Grid', False
        for cell, text, w in zip(table.rows[0].cells, ('STT', 'Văn bản, điều khoản', 'Trang PDF', 'Mã đoạn'),
                                 (Cm(1.2), Cm(10.8), Cm(2), Cm(2))):
            cell.width = w
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            cell.paragraphs[0].add_run(text).bold = True
        for ref in used:
            s = sources[ref]
            cells = table.add_row().cells
            cells[0].paragraphs[0].add_run(f'[{numbers[ref]}]')
            cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            cite = cells[1].paragraphs[0]
            cite.alignment = WD_ALIGN_PARAGRAPH.LEFT
            cite.add_run(', '.join(s[k] for k in ('article', 'clause', 'point') if s.get(k)) + ', ' + s['document_number']).bold = True
            if s.get('version_note'):
                cite.add_run('\n' + s['version_note']).italic = True
            cite.add_run('\n')
            link = OxmlElement('w:hyperlink')
            link.set(qn('r:id'), cite.part.relate_to(s['source_url'], RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
            run = OxmlElement('w:r')
            props = OxmlElement('w:rPr')
            for tag, val in (('w:u', 'single'), ('w:sz', '20')):
                el = OxmlElement(tag)
                el.set(qn('w:val'), val)
                props.append(el)
            run.append(props)
            text = OxmlElement('w:t')
            text.text = s['source_url']
            run.append(text)
            link.append(run)
            cite._p.append(link)
            cells[2].paragraphs[0].add_run(str(s['source_page']) if s.get('source_page') is not None else '–')
            cells[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            cells[3].paragraphs[0].add_run(ref)
            cells[3].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            for cell, w in zip(cells, (Cm(1.2), Cm(10.8), Cm(2), Cm(2))):
                cell.width = w
        for col, w in zip(table.columns, (Cm(1.2), Cm(10.8), Cm(2), Cm(2))):
            col.width = w  # Word đọc độ rộng ở lưới cột, không chỉ ở từng ô
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    para.paragraph_format.space_after = Pt(2)
                    for r in para.runs:
                        r.font.size = Pt(11)

    doc.add_heading(f'{ROMAN[n]}. Giới hạn sử dụng', 1)
    for value in LIMITS:
        doc.add_paragraph(value, style='List Bullet')

    people = dict(info)
    author = people.get('Người sửa') or people.get('Người tra cứu') or ''
    reviewer = (review or {}).get('by') if (review or {}).get('status') in ('approved', 'rejected') else ''
    doc.add_paragraph()
    sign = doc.add_table(rows=3, cols=2)
    _no_borders(sign)
    for col, (role, name, when) in enumerate((
            ('NGƯỜI SOẠN', author, people.get('Thời điểm sửa') or people.get('Thời điểm tra cứu') or ''),
            ('NGƯỜI THẨM ĐỊNH', reviewer or '(chưa thẩm định)', (review or {}).get('at') if reviewer else ''))):
        for row, (text, bold) in enumerate(((role, True), (name, False), (when, False))):
            para = sign.cell(row, col).paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = para.add_run(text)
            run.bold, run.font.size = bold, Pt(12)
    stream = BytesIO()
    doc.save(stream)
    return stream.getvalue()


def export_backend_research_docx(response, details, *, matter_id, title='Ý kiến nghiên cứu thuế'):
    """Export the current authorized API result, never reconstruct history JSON."""
    from ai_engine.synthesis.backend_adapter import prepare_backend_export

    result, sources = prepare_backend_export(response, details, matter_id=matter_id)
    return export_research_docx(result, sources, title=title, matter_id=matter_id)


def docx_to_pdf(content: bytes) -> bytes | None:
    """Đổi file Word sang PDF bằng LibreOffice (Docker cài sẵn) để PDF giống hệt bản Word. Máy chưa có LibreOffice -> None."""
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice is None:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "bao-cao.docx"
        src.write_bytes(content)
        # Hồ sơ LibreOffice riêng cho mỗi lần đổi: 2 người xuất cùng lúc không tranh nhau 1 hồ sơ
        subprocess.run([soffice, f"-env:UserInstallation=file:///{Path(tmp).as_posix().lstrip('/')}/profile",
                        "--headless", "--convert-to", "pdf", "--outdir", tmp, str(src)],
                       check=True, capture_output=True, timeout=90)
        return (Path(tmp) / "bao-cao.pdf").read_bytes()


CSV_COLUMNS = ("id", "answer_version", "created_at", "actor", "question", "tax_type", "tax_period", "research_as_of",
               "material_facts", "status", "review_status", "reviewed_by", "reviewed_at", "citations", "answer")


def _cell(value) -> str:
    text = "" if value is None else str(value)
    # Chặn chèn công thức khi mở bằng Excel (CSV injection): ô bắt đầu bằng = + - @ thì thêm dấu nháy
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def history_csv(rows: list[dict]) -> bytes:
    """RFP DAT 04: xuất lịch sử hồ sơ dạng CSV (UTF-8 có BOM để Excel đọc đúng tiếng Việt)."""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(CSV_COLUMNS)
    for h in rows:
        cites = "; ".join(f"{c.get('legal_identifier') or c.get('title') or ''} Điều {c.get('dieu') or ''}"
                          f"{' Khoản ' + str(c['khoan']) if c.get('khoan') else ''}".strip() for c in h["citations"])
        values = {**h, "status": (h.get("research_result") or {}).get("status"), "citations": cites}
        writer.writerow([_cell(values.get(col)) for col in CSV_COLUMNS])
    return ("\ufeff" + out.getvalue()).encode("utf-8")
