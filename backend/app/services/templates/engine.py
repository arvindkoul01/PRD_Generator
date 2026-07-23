import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.template import Template
from app.schemas.template import TemplateCreate, TemplateUpdate


def _sorted_sections(sections: list[dict]) -> list[dict]:
    return sorted(sections, key=lambda s: s.get("order", 0))


async def create_template(db: AsyncSession, payload: TemplateCreate) -> Template:
    template = Template(
        name=payload.name,
        product_line=payload.product_line,
        version=payload.version,
        description=payload.description,
        sections=[s.model_dump() for s in payload.sections],
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)
    return template


async def list_templates(db: AsyncSession, *, product_line: str | None = None) -> list[Template]:
    stmt = select(Template)
    if product_line:
        stmt = stmt.where(Template.product_line == product_line)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_template(db: AsyncSession, template_id: uuid.UUID) -> Template | None:
    return await db.get(Template, template_id)


async def update_template(db: AsyncSession, template: Template, payload: TemplateUpdate) -> Template:
    data = payload.model_dump(exclude_unset=True, exclude={"sections"})
    for field, value in data.items():
        setattr(template, field, value)
    if payload.sections is not None:
        template.sections = [s.model_dump() for s in payload.sections]
    await db.commit()
    await db.refresh(template)
    return template


async def delete_template(db: AsyncSession, template: Template) -> None:
    await db.delete(template)
    await db.commit()


def ordered_sections(template: Template) -> list[dict]:
    return _sorted_sections(template.sections)
