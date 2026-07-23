"""Runs the full verification agent pool and rolls scores into a composite.

Runs automatically after generation and again on every manual edit (PRD
6.4/6.5, FR-6/8). Each agent is independent; if one fails, the composite
degrades gracefully (averaged over whatever succeeded) rather than
silently reporting a false score (PRD 11 "Reliability").
"""

import logging

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import VerificationAgentType
from app.models.generation import SectionDraft
from app.models.project import Project
from app.models.provider import ModelProviderConfig
from app.models.verification import VerificationResult
from app.services.verification import completeness, consistency, freshness, grounding
from app.services.verification.base import VerificationOutcome

logger = logging.getLogger(__name__)


def pick_verifier(project: Project, providers: list[ModelProviderConfig]) -> ModelProviderConfig:
    """Choose which configured model powers the verification pool for a project.

    Defaults to the project's arbiter (if set), else any provider flagged
    verification-capable, else whatever's configured. PRD 9 leaves "should
    verification be model-agnostic or standardized" as an open question -
    this keeps it user-configurable (per-project arbiter) rather than
    hardcoding a specific model.
    """
    if project.arbiter_provider_id:
        arbiter = next((p for p in providers if p.id == project.arbiter_provider_id), None)
        if arbiter:
            return arbiter
    verification_capable = [p for p in providers if p.is_verification_capable]
    return (verification_capable or providers)[0]


async def _replace_result(
    db: AsyncSession, section_draft_id, agent_type: VerificationAgentType, outcome: VerificationOutcome
) -> None:
    await db.execute(
        delete(VerificationResult).where(
            VerificationResult.section_draft_id == section_draft_id,
            VerificationResult.agent_type == agent_type.value,
        )
    )
    db.add(
        VerificationResult(
            section_draft_id=section_draft_id,
            agent_type=agent_type.value,
            score=outcome.score,
            succeeded=outcome.succeeded,
            details=outcome.details,
        )
    )


async def _safe(agent_type: VerificationAgentType, coro):
    """Await `coro`, degrading to a single failed VerificationOutcome on error.

    `coro` may resolve to either a VerificationOutcome (per-section agents)
    or a dict[str, VerificationOutcome] (the cross-section consistency
    agent) - callers know which shape to expect from the agent they passed.
    """
    try:
        return await coro
    except Exception as exc:  # noqa: BLE001 - degrade, don't crash the whole pass
        logger.warning("Verification agent %s failed: %s", agent_type.value, exc)
        return VerificationOutcome(score=0.0, succeeded=False, details={"error": str(exc)})


async def _verify_one_section(
    db: AsyncSession,
    section: SectionDraft,
    consistency_outcome: VerificationOutcome,
    required_fields: list[dict],
    verifier: ModelProviderConfig,
) -> None:
    grounding_outcome, completeness_outcome, freshness_outcome = [
        await _safe(agent_type, coro)
        for agent_type, coro in [
            (VerificationAgentType.GROUNDING, grounding.run(verifier, section.content, section.sources)),
            (
                VerificationAgentType.COMPLETENESS,
                completeness.run(verifier, section.content, required_fields),
            ),
            (VerificationAgentType.FRESHNESS, freshness.run(section.sources)),
        ]
    ]

    await _replace_result(db, section.id, VerificationAgentType.GROUNDING, grounding_outcome)
    await _replace_result(db, section.id, VerificationAgentType.COMPLETENESS, completeness_outcome)
    await _replace_result(db, section.id, VerificationAgentType.FRESHNESS, freshness_outcome)
    await _replace_result(db, section.id, VerificationAgentType.CONSISTENCY, consistency_outcome)


async def verify_sections(
    db: AsyncSession,
    sections: list[SectionDraft],
    required_fields_by_key: dict[str, list[dict]],
    verifier: ModelProviderConfig,
) -> None:
    """Re-run all four agents for every given section (same generation run).

    Consistency is inherently cross-section, so it's computed once over the
    full set and then distributed; the other three are computed per-section.
    """
    consistency_outcomes = await _safe(
        VerificationAgentType.CONSISTENCY,
        consistency.run(verifier, [(s.section_key, s.content) for s in sections]),
    )
    if not isinstance(consistency_outcomes, dict):
        # _safe degraded to a single VerificationOutcome; apply it to every section.
        consistency_outcomes = {s.section_key: consistency_outcomes for s in sections}

    for section in sections:
        await _verify_one_section(
            db,
            section,
            consistency_outcomes.get(section.section_key, VerificationOutcome(score=0.0, succeeded=False)),
            required_fields_by_key.get(section.section_key, []),
            verifier,
        )
    await db.commit()


async def composite_for_section(db: AsyncSession, section_draft_id) -> tuple[float | None, bool, list[VerificationResult]]:
    result = await db.execute(
        select(VerificationResult).where(VerificationResult.section_draft_id == section_draft_id)
    )
    results = list(result.scalars().all())
    succeeded = [r for r in results if r.succeeded]
    if not succeeded:
        return None, True, results
    composite = sum(r.score for r in succeeded) / len(succeeded)
    degraded = len(succeeded) < len(VerificationAgentType)
    return composite, degraded, results
