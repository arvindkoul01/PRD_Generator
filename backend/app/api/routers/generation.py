import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.generation import GenerationRun, SectionDraft
from app.models.project import Project
from app.schemas.generation import GenerationRunRead, SectionDraftRead
from app.services.llm.registry import get_providers_by_ids
from app.services.orchestration.pipeline import run_generation
from app.services.templates.engine import get_template, ordered_sections
from app.services.verification.composite import pick_verifier, verify_sections

router = APIRouter(tags=["generation"])


@router.post("/projects/{project_id}/generate", response_model=GenerationRunRead, status_code=201)
async def start_generation(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    template = await get_template(db, project.template_id)
    if template is None:
        raise HTTPException(status_code=422, detail="Project's template no longer exists")

    generation_run = GenerationRun(project_id=project.id)
    db.add(generation_run)
    await db.commit()
    await db.refresh(generation_run)

    # Phase 1 runs generation inline within the request; PRD 11 flags a real
    # job queue (Celery/Temporal) as required before production rollout for
    # large multi-section PRDs, since FastAPI alone will block/timeout.
    await run_generation(db, generation_run, project, template)

    providers = await get_providers_by_ids(db, [uuid.UUID(str(pid)) for pid in project.provider_ids])
    if providers and generation_run.status == "completed":
        verifier = pick_verifier(project, providers)
        result = await db.execute(
            select(SectionDraft).where(SectionDraft.generation_run_id == generation_run.id)
        )
        sections = list(result.scalars().all())
        required_fields_by_key = {
            s["key"]: [f for f in s.get("required_fields", [])] for s in ordered_sections(template)
        }
        await verify_sections(db, sections, required_fields_by_key, verifier)

    await db.refresh(generation_run)
    return generation_run


@router.get("/generation-runs/{run_id}", response_model=GenerationRunRead)
async def get_generation_run(run_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    run = await db.get(GenerationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Generation run not found")
    return run


@router.get("/generation-runs/{run_id}/sections", response_model=list[SectionDraftRead])
async def list_sections(run_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(SectionDraft)
        .where(SectionDraft.generation_run_id == run_id)
        .order_by(SectionDraft.section_order)
    )
    return list(result.scalars().all())


@router.get("/projects/{project_id}/generation-runs", response_model=list[GenerationRunRead])
async def list_generation_runs(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(GenerationRun)
        .where(GenerationRun.project_id == project_id)
        .order_by(GenerationRun.created_at.desc())
    )
    return list(result.scalars().all())
