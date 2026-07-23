import io

from docx import Document as DocxDocument

from app.services.export.docx_exporter import export_docx
from app.services.export.markdown_exporter import export_markdown, export_source_appendix


def test_export_markdown_contains_no_scores_or_citation_markers():
    sections = [("Overview", "This is the overview content."), ("Risks", "Some risk text.")]
    output = export_markdown("My PRD", sections)

    assert "# My PRD" in output
    assert "## Overview" in output
    assert "This is the overview content." in output
    assert "## Risks" in output
    # Clean export: no accuracy scores, no [source] markers
    assert "score" not in output.lower()
    assert "[internal" not in output.lower()
    assert "[external" not in output.lower()


def test_export_markdown_empty_section_placeholder():
    output = export_markdown("Doc", [("Overview", "")])
    assert "_(empty section)_" in output


def test_export_docx_roundtrip_has_headings_and_body():
    sections = [("Overview", "Para one.\n\nPara two."), ("Goals", "Goal text.")]
    payload = export_docx("My PRD", sections)

    doc = DocxDocument(io.BytesIO(payload))
    texts = [p.text for p in doc.paragraphs]
    assert "My PRD" in texts
    assert "Overview" in texts
    assert "Para one." in texts
    assert "Goals" in texts
    assert "Goal text." in texts


def test_export_source_appendix_lists_sources_and_flags_staleness():
    sections = [
        (
            "Overview",
            [
                {"source_type": "internal", "title": "Old PRD", "ref": "doc-1", "is_latest_version": False},
                {"source_type": "external", "title": "Matter Spec", "ref": "https://example.com"},
            ],
        )
    ]
    output = export_source_appendix("My PRD", sections)

    assert "Source Appendix" in output
    assert "INTERNAL" in output
    assert "Old PRD" in output
    assert "stale" in output.lower()
    assert "EXTERNAL" in output
    assert "Matter Spec" in output


def test_export_source_appendix_notes_no_sources():
    output = export_source_appendix("My PRD", [("Overview", [])])
    assert "No sources retrieved for this section" in output
