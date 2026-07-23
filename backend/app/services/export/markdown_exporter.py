"""Clean Markdown export (PRD 6.6): no scores, no citation markers, no agent flags."""


def export_markdown(document_title: str, sections: list[tuple[str, str]]) -> str:
    lines = [f"# {document_title}", ""]
    for title, content in sections:
        lines.append(f"## {title}")
        lines.append("")
        lines.append(content.strip() or "_(empty section)_")
        lines.append("")
    return "\n".join(lines)


def export_source_appendix(document_title: str, sections: list[tuple[str, list[dict]]]) -> str:
    """A separate, optional traceable reference log (PRD 6.6) - never embedded in the main export."""
    lines = [f"# {document_title} - Source Appendix", ""]
    for title, sources in sections:
        lines.append(f"## {title}")
        if not sources:
            lines.append("_No sources retrieved for this section._")
        for s in sources:
            staleness = "" if s.get("is_latest_version", True) else " _(stale - newer version exists)_"
            lines.append(f"- **[{s['source_type'].upper()}]** {s['title']} — {s['ref']}{staleness}")
        lines.append("")
    return "\n".join(lines)
