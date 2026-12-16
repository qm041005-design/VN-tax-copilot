"""Export structured research drafts to DOCX bytes without writing user paths."""
import re
from io import BytesIO
from urllib.parse import urlparse

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.opc.constants import RELATIONSHIP_TYPE

from ai_engine.synthesis.prompt_templates import SECTION_LABELS


def _text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Expected nonempty text')
    if any(ord(c) < 32 and c not in '\n\r\t' for c in value):
        raise ValueError('XML control characters are not allowed')
    return value


BLUE, GREY, RED, GREEN = RGBColor(0x1F, 0x3A, 0x5F), RGBColor(0x66, 0x66, 0x66), RGBColor(0xB0, 0x00, 0x20), RGBColor(0x1E, 0x7B, 0x34)


def _line(doc, label, value, size=None, color=None):
    """Đoạn 'Nhãn: giá trị' với nhãn in đậm; text đoạn văn giữ nguyên 'Nhãn: giá trị'."""
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    for text, bold in ((f'{label}: ', True), (value, False)):
        run = p.add_run(text)
        run.bold = bold
        if size:
            run.font.size = size
        if color:
            run.font.color.rgb = color
    return p


REVIEW_BANNERS = {
    'approved': ('ĐÃ ĐƯỢC CHUYÊN GIA PHÊ DUYỆT', 'Đã được chuyên gia thẩm định', 'Nhận xét'),
    'rejected': ('CHUYÊN GIA ĐÃ TỪ CHỐI - KHÔNG DÙNG LÀM CĂN CỨ', 'Chuyên gia đã từ chối bản nháp này', 'Lý do từ chối'),
    'superseded': ('ĐÃ CÓ PHIÊN BẢN MỚI THAY THẾ - KHÔNG DÙNG BẢN NÀY', 'Bản này đã được thay bằng phiên bản mới', 'Nhận xét'),
}


def export_research_docx(result, sources, *, title='Báo cáo nghiên cứu thuế', matter_id='', info=(), review=None):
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
    section.left_margin = section.right_margin = Cm(2.2)
    for name, size in (('Normal', 11), ('Title', 20), ('Heading 1', 13)):
        style = doc.styles[name]
        style.font.name, style.font.size = 'Arial', Pt(size)  # một font cho cả tài liệu, tiêu đề không lệch sang Calibri
        for attr in ('w:asciiTheme', 'w:hAnsiTheme'):  # font theo theme của Word được ưu tiên hơn tên font
            style.element.rPr.rFonts.attrib.pop(qn(attr), None)
        if name != 'Normal':
            style.font.color.rgb, style.font.bold = BLUE, True
    doc.styles['Normal'].paragraph_format.space_after = Pt(6)
    doc.styles['Heading 1'].paragraph_format.space_before = Pt(14)
    banner = REVIEW_BANNERS.get((review or {}).get('status'))
    for part, text in ((section.header, 'THTax | Vietnam Tax Research Copilot'),
                       (section.footer, banner[1] if banner else 'Dự thảo nghiên cứu - Chờ chuyên gia thẩm định')):
        run = part.paragraphs[0].add_run(text)
        run.font.size, run.font.color.rgb = Pt(8), GREY
    doc.add_heading(_text(title), 0)
    stamp = doc.add_paragraph().add_run(banner[0] if banner else 'DỰ THẢO - CHƯA ĐƯỢC CHUYÊN GIA PHÊ DUYỆT')
    stamp.bold, stamp.font.size = True, Pt(12)
    stamp.font.color.rgb = GREEN if (review or {}).get('status') == 'approved' else RED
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
    numbers = {ref: i + 1 for i, ref in enumerate(used)}
    n = 0
    for key, label in SECTION_LABELS.items():
        if not sections[key] and result['status'] != 'draft':
            continue  # hỏi lại / từ chối: phần trống là cố ý, không in 6 dòng "chưa có nội dung"
        n += 1
        doc.add_heading(f'{n}. {label}', 1)
        for item in sections[key]:
            suffix = ' '.join(f'[{numbers[r]}]' for r in item['citation_ids'])
            doc.add_paragraph(item['text'] + (' ' + suffix if suffix else ''))
        if not sections[key]:
            doc.add_paragraph('Chưa có nội dung.')
    for key, label in [('clarification_questions', 'Thông tin cần làm rõ'), ('warnings', 'Lưu ý nghiên cứu')]:
        values = [v for v in result[key] if not re.fullmatch(r'[a-z0-9_]+', v)]  # bỏ mã lý do kỹ thuật (missing_context...)
        if values:
            doc.add_heading(label, 1)
            for value in values:
                doc.add_paragraph(value, style='List Bullet')
    if used:
        doc.add_heading('Danh mục nguồn trích dẫn', 1)
    for ref in used:
        s = sources[ref]
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(8)
        p.add_run(f'[{numbers[ref]}] ' + ', '.join(s[k] for k in ('document_number', 'article', 'clause', 'point') if s.get(k))).bold = True
        meta = [f"Trang PDF {s['source_page']}"] if s.get('source_page') is not None else []
        meta += [s['version_note']] if s.get('version_note') else []
        meta.append('Mã đoạn nguồn: ' + ref)
        run = p.add_run('\n' + ' · '.join(meta) + '\n')
        run.font.size, run.font.color.rgb = Pt(9), GREY
        link = OxmlElement('w:hyperlink')
        link.set(qn('r:id'), p.part.relate_to(s['source_url'], RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
        run = OxmlElement('w:r')
        props = OxmlElement('w:rPr')
        for tag, val in (('w:color', '0563C1'), ('w:u', 'single'), ('w:sz', '18')):
            el = OxmlElement(tag)
            el.set(qn('w:val'), val)
            props.append(el)
        run.append(props)
        text = OxmlElement('w:t')
        text.text = s['source_url']
        run.append(text)
        link.append(run)
        p._p.append(link)
    stream = BytesIO()
    doc.save(stream)
    return stream.getvalue()


def export_backend_research_docx(response, details, *, matter_id, title='Báo cáo nghiên cứu thuế'):
    """Export the current authorized API result, never reconstruct history JSON."""
    from ai_engine.synthesis.backend_adapter import prepare_backend_export

    result, sources = prepare_backend_export(response, details, matter_id=matter_id)
    return export_research_docx(result, sources, title=title, matter_id=matter_id)
