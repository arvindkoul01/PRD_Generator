"""Clean Word export (PRD 6.6): matches exactly what the PM signed off on."""

import io

from docx import Document as DocxDocument


def export_docx(document_title: str, sections: list[tuple[str, str]]) -> bytes:
    doc = DocxDocument()
    doc.add_heading(document_title, level=0)

    for title, content in sections:
        doc.add_heading(title, level=1)
        body = content.strip() or "(empty section)"
        for paragraph in body.split("\n\n"):
            doc.add_paragraph(paragraph.strip())

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
