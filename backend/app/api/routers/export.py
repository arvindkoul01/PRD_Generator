import io
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.generation import GenerationRun, SectionDraft
from app.models.project import Project
from app.services.export.docx_exporter import export_docx
from app.services.export.markdown_exporter import export_markdown, export_source_appendix
from app.services.export.pdf_exporter import PdfExportUnavailable, export_pdf
from app.services.templates.engine import get_template, ordered_sections

router = APIRouter(tags=["export"])

_MEDIA_TYPES = {
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "markdown": "text/markdown",
    "pdf": "application/pdf",
}


async def _ordered_content(db: AsyncSession, run: GenerationRun, template) -> list[tuple[str, str, list[dict]]]:
    result = await db.execute(
        select(SectionDraft).where(SectionDraft.generation_run_id == run.id)
    )
    drafts_by_key = {s.section_key: s for s in result.scalars().all()}
    ordered = []
    for section_spec in ordered_sections(template):
        draft = drafts_by_key.get(section_spec["key"])
        ordered.append(
            (section_spec["title"], draft.content if draft else "", draft.sources if draft else [])
        )
    return ordered


@router.get("/generation-runs/{run_id}/export")
async def export_generation_run(
    run_id: uuid.UUID,
    format: str = Query("docx", pattern="^(docx|markdown|pdf)$"),
    include_appendix: bool = False,
    db: AsyncSession = Depends(get_db),
):
    run = await db.get(GenerationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Generation run not found")
    project = await db.get(Project, run.project_id)
    template = await get_template(db, project.template_id)
    if template is None:
        raise HTTPException(status_code=422, detail="Project's template no longer exists")

    ordered = await _ordered_content(db, run, template)
    sections = [(title, content) for title, content, _sources in ordered]

    if format == "docx":
        payload = export_docx(template.name, sections)
        filename = f"{template.name}.docx"
    elif format == "markdown":
        payload = export_markdown(template.name, sections).encode("utf-8")
        filename = f"{template.name}.md"
    else:
        try:
            payload = export_pdf(template.name, sections)
        except PdfExportUnavailable as exc:
            raise HTTPException(status_code=501, detail=str(exc)) from exc
        filename = f"{template.name}.pdf"

    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return StreamingResponse(io.BytesIO(payload), media_type=_MEDIA_TYPES[format], headers=headers)


@router.get("/generation-runs/{run_id}/export/source-appendix")
async def export_appendix(run_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Separate, optional source appendix (PRD 6.6) - never embedded in the main export."""
    run = await db.get(GenerationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Generation run not found")
    project = await db.get(Project, run.project_id)
    template = await get_template(db, project.template_id)
    if template is None:
        raise HTTPException(status_code=422, detail="Project's template no longer exists")

    ordered = await _ordered_content(db, run, template)
    appendix = export_source_appendix(template.name, [(title, sources) for title, _c, sources in ordered])
    headers = {"Content-Disposition": f'attachment; filename="{template.name}-source-appendix.md"'}
    return StreamingResponse(
        io.BytesIO(appendix.encode("utf-8")), media_type="text/markdown", headers=headers
    )
