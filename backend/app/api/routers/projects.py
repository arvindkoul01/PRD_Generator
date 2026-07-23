import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectRead
from app.services.templates.engine import get_template

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectRead, status_code=201)
async def create_project(payload: ProjectCreate, db: AsyncSession = Depends(get_db)):
    template = await get_template(db, payload.template_id)
    if template is None:
        raise HTTPException(status_code=422, detail="template_id does not reference an existing template")

    project = Project(
        name=payload.name,
        template_id=payload.template_id,
        retrieval_scope_tags=payload.retrieval_scope_tags,
        reconciliation_strategy=payload.reconciliation_strategy.value,
        provider_ids=[str(pid) for pid in payload.provider_ids],
        arbiter_provider_id=payload.arbiter_provider_id,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


@router.get("", response_model=list[ProjectRead])
async def list_projects(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project))
    return list(result.scalars().all())


@router.get("/{project_id}", response_model=ProjectRead)
async def get_project(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project
