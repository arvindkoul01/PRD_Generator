"""PDF export via WeasyPrint (PRD 10).

Optional dependency (`pip install -r requirements-pdf.txt`) since WeasyPrint
needs system libs (cairo/pango) that aren't always available - importing it
lazily keeps the rest of the app usable without it installed.
"""

from markdown_it import MarkdownIt

_md = MarkdownIt()


class PdfExportUnavailable(RuntimeError):
    pass


def export_pdf(document_title: str, sections: list[tuple[str, str]]) -> bytes:
    try:
        from weasyprint import HTML
    except ImportError as exc:
        raise PdfExportUnavailable(
            "PDF export requires the optional 'pdf' extra: pip install -r requirements-pdf.txt"
        ) from exc

    body_html = "".join(
        f"<h2>{title}</h2>{_md.render(content.strip() or '(empty section)')}" for title, content in sections
    )
    html = f"<html><head><meta charset='utf-8'><title>{document_title}</title></head>" f"<body><h1>{document_title}</h1>{body_html}</body></html>"
    return HTML(string=html).write_pdf()
