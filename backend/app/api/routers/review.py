import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.generation import GenerationRun, SectionDraft
from app.models.project import Project
from app.schemas.generation import SectionEdit
from app.schemas.review import SectionReview
from app.services.llm.registry import get_providers_by_ids
from app.services.templates.engine import get_template, ordered_sections
from app.services.verification.composite import composite_for_section, pick_verifier, verify_sections

router = APIRouter(tags=["review"])


@router.patch("/sections/{section_id}", response_model=SectionReview)
async def edit_section(section_id: uuid.UUID, payload: SectionEdit, db: AsyncSession = Depends(get_db)):
    section = await db.get(SectionDraft, section_id)
    if section is None:
        raise HTTPException(status_code=404, detail="Section not found")

    section.content = payload.content
    section.is_manually_edited = True
    await db.commit()
    await db.refresh(section)

    generation_run = await db.get(GenerationRun, section.generation_run_id)
    project = await db.get(Project, generation_run.project_id)
    template = await get_template(db, project.template_id)
    providers = await get_providers_by_ids(db, [uuid.UUID(str(pid)) for pid in project.provider_ids])

    if providers and template is not None:
        # Editing triggers re-verification only, not re-generation (PRD FR-8).
        # Consistency is cross-section, so every section in the run is
        # re-scored even though only one was edited.
        result = await db.execute(
            select(SectionDraft).where(SectionDraft.generation_run_id == generation_run.id)
        )
        all_sections = list(result.scalars().all())
        required_fields_by_key = {
            s["key"]: s.get("required_fields", []) for s in ordered_sections(template)
        }
        verifier = pick_verifier(project, providers)
        await verify_sections(db, all_sections, required_fields_by_key, verifier)

    await db.refresh(section)
    return await _build_review(db, section)


@router.get("/sections/{section_id}/review", response_model=SectionReview)
async def get_section_review(section_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    section = await db.get(SectionDraft, section_id)
    if section is None:
        raise HTTPException(status_code=404, detail="Section not found")
    return await _build_review(db, section)


async def _build_review(db: AsyncSession, section: SectionDraft) -> SectionReview:
    composite, degraded, results = await composite_for_section(db, section.id)
    return SectionReview(
        section=section, verification_results=results, composite_score=composite, degraded=degraded
    )
