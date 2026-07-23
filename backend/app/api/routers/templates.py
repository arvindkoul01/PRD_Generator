import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.template import TemplateCreate, TemplateRead, TemplateUpdate
from app.services.templates import engine

router = APIRouter(prefix="/templates", tags=["templates"])


@router.post("", response_model=TemplateRead, status_code=201)
async def create_template(payload: TemplateCreate, db: AsyncSession = Depends(get_db)):
    return await engine.create_template(db, payload)


@router.get("", response_model=list[TemplateRead])
async def list_templates(product_line: str | None = None, db: AsyncSession = Depends(get_db)):
    return await engine.list_templates(db, product_line=product_line)


@router.get("/{template_id}", response_model=TemplateRead)
async def get_template(template_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    template = await engine.get_template(db, template_id)
    if template is None:
        raise HTTPException(status_code=404, detail="Template not found")
    return template


@router.put("/{template_id}", response_model=TemplateRead)
async def update_template(
    template_id: uuid.UUID, payload: TemplateUpdate, db: AsyncSession = Depends(get_db)
):
    template = await engine.get_template(db, template_id)
    if template is None:
        raise HTTPException(status_code=404, detail="Template not found")
    return await engine.update_template(db, template, payload)


@router.delete("/{template_id}", status_code=204)
async def delete_template(template_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    template = await engine.get_template(db, template_id)
    if template is None:
        raise HTTPException(status_code=404, detail="Template not found")
    await engine.delete_template(db, template)
