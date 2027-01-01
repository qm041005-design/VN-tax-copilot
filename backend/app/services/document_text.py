"""Lấy chữ từ một tệp khách hàng (chưa tin cậy). Chạy như tiến trình con để tệp độc không làm treo server:
    python -I document_text.py pdf|docx  < tệp  > chữ (UTF-8)
Tệp hỏng, có mật khẩu, có macro, nén quá mức hoặc quá dài -> thoát mã khác 0. PDF scan không có lớp chữ -> chuỗi rỗng.
"""
import io
import sys
import zipfile

MAX_PAGES = 500
MAX_UNZIPPED = 100 * 1024 * 1024  # chặn "bom nén": tệp docx nhỏ nhưng bung ra rất lớn
MAX_CHARS = 1_000_000


def pdf_text(data: bytes) -> str:
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        raise ValueError("PDF có mật khẩu")
    if not 0 < len(reader.pages) <= MAX_PAGES:
        raise ValueError("PDF không có trang hoặc quá nhiều trang")
    return "\n".join(page.extract_text() for page in reader.pages)


def docx_text(data: bytes) -> str:
    from docx import Document
    from docx.table import Table
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if sum(i.file_size for i in z.infolist()) > MAX_UNZIPPED or any("vbaproject" in n.lower() for n in z.namelist()):
            raise ValueError("DOCX nén quá mức hoặc có macro")
    lines = []
    for block in Document(io.BytesIO(data)).iter_inner_content():
        lines += ["\t".join(c.text for c in row.cells) for row in block.rows] if isinstance(block, Table) else [block.text]
    return "\n".join(lines)


if __name__ == "__main__":
    text = {"pdf": pdf_text, "docx": docx_text}[sys.argv[1]](sys.stdin.buffer.read()).replace("\x00", "").strip()
    if len(text) > MAX_CHARS:
        raise ValueError("Tệp quá dài")
    sys.stdout.buffer.write(text.encode("utf-8", "replace"))
