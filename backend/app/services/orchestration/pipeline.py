"""Section-by-section generation pipeline (PRD 6, FR-5).

The template turns each section into a discrete generation task so models
are never asked to freeform an entire PRD at once (PRD 6.2). Per NFR
"Latency", both the per-section model fan-out and the sections themselves
run concurrently via asyncio.gather rather than sequentially.
"""

import asyncio
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import GenerationStatus, ReconciliationStrategy
from app.models.generation import GenerationRun, SectionDraft
from app.models.project import Project
from app.models.provider import ModelProviderConfig
from app.models.template import Template
from app.services.llm import connector
from app.services.llm.registry import get_provider, get_providers_by_ids
from app.services.orchestration.reconciliation import reconcile
from app.services.rag.retrieval import retrieve
from app.services.templates.engine import ordered_sections

_SECTION_PROMPT = """You are drafting ONE section of a Product Requirements Document.

Section: {title}
Intent: {intent}
Required structured fields: {required_fields}

Use ONLY the retrieved context below to ground any specific factual or competitive claim. If the \
context doesn't cover something the section needs, write the section anyway but do not invent \
specifics (numbers, competitor facts, dates) that aren't supported - state the gap instead.

Retrieved context:
{context}

Write only this section's content (no preamble, no restating the section title).
"""


def _format_context(chunks) -> str:
    if not chunks:
        return "(no retrieved context available)"
    return "\n\n".join(
        f"[{c.source_type.upper()} | {c.title}]\n{c.excerpt}" for c in chunks
    )


async def _draft_with_provider(
    provider: ModelProviderConfig, prompt: str
) -> tuple[str, str]:
    result = await connector.complete(provider, [{"role": "user", "content": prompt}])
    return provider.name, result.content


async def _generate_section(
    db: AsyncSession,
    generation_run: GenerationRun,
    project: Project,
    section: dict,
    providers: list[ModelProviderConfig],
    arbiter: ModelProviderConfig | None,
) -> SectionDraft:
    retrieved = await retrieve(
        f"{section['title']}: {section['intent']}",
        scope_tags=project.retrieval_scope_tags,
    )
    prompt = _SECTION_PROMPT.format(
        title=section["title"],
        intent=section["intent"],
        required_fields=section.get("required_fields") or "none",
        context=_format_context(retrieved),
    )

    draft_results = await asyncio.gather(
        *(_draft_with_provider(p, prompt) for p in providers), return_exceptions=True
    )
    drafts: list[tuple[str, str]] = []
    model_outputs = []
    for p, res in zip(providers, draft_results, strict=True):
        if isinstance(res, Exception):
            model_outputs.append({"provider_id": str(p.id), "provider_name": p.name, "content": f"[generation failed: {res}]"})
            continue
        name, content = res
        drafts.append((name, content))
        model_outputs.append({"provider_id": str(p.id), "provider_name": name, "content": content})

    strategy = ReconciliationStrategy(project.reconciliation_strategy)
    reconciled = await reconcile(strategy, drafts, arbiter=arbiter, section_title=section["title"])

    content = reconciled.content
    if not content and drafts:
        # Manual mode (or a single successful draft): default to the first
        # draft as a starting point - the PM is expected to pick/hand-merge
        # from the side-by-side model_outputs regardless.
        content = drafts[0][1]

    sources = [
        {
            "source_type": c.source_type,
            "title": c.title,
            "ref": c.ref,
            "excerpt": c.excerpt,
            "is_latest_version": c.is_latest_version,
        }
        for c in retrieved
    ]

    section_draft = SectionDraft(
        generation_run_id=generation_run.id,
        section_key=section["key"],
        section_order=section.get("order", 0),
        content=content,
        model_outputs=model_outputs,
        disagreement_flags=reconciled.disagreement_flags,
        sources=sources,
    )
    db.add(section_draft)
    return section_draft


async def run_generation(db: AsyncSession, generation_run: GenerationRun, project: Project, template: Template) -> None:
    providers = await get_providers_by_ids(db, [uuid.UUID(str(pid)) for pid in project.provider_ids])
    if not providers:
        generation_run.status = GenerationStatus.FAILED.value
        generation_run.error_message = "No active providers configured for this project."
        await db.commit()
        return

    arbiter = None
    if project.arbiter_provider_id:
        arbiter = await get_provider(db, project.arbiter_provider_id)

    generation_run.status = GenerationStatus.RUNNING.value
    await db.commit()

    try:
        sections = ordered_sections(template)
        await asyncio.gather(
            *(
                _generate_section(db, generation_run, project, section, providers, arbiter)
                for section in sections
            )
        )
        generation_run.status = GenerationStatus.COMPLETED.value
    except Exception as exc:  # noqa: BLE001 - persisted so the API can surface it
        generation_run.status = GenerationStatus.FAILED.value
        generation_run.error_message = str(exc)

    await db.commit()
