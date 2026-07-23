import uuid
from unittest.mock import AsyncMock, patch

import pytest

from app.models.enums import VerificationAgentType
from app.models.generation import GenerationRun, SectionDraft
from app.models.project import Project
from app.models.provider import ModelProviderConfig
from app.models.template import Template
from app.services.verification.composite import composite_for_section, pick_verifier, verify_sections

_EMPTY_LLM_RESPONSE = {"claims": [], "gaps": [], "contradictions": []}


async def _seed(db_session):
    template = Template(name="T", sections=[{"key": "overview", "title": "Overview", "intent": "x"}])
    db_session.add(template)
    await db_session.flush()

    provider = ModelProviderConfig(name="Verifier", litellm_model="openai/gpt-4o")
    db_session.add(provider)
    await db_session.flush()

    project = Project(
        name="P",
        template_id=template.id,
        provider_ids=[str(provider.id)],
        arbiter_provider_id=provider.id,
    )
    db_session.add(project)
    await db_session.flush()

    run = GenerationRun(project_id=project.id, status="completed")
    db_session.add(run)
    await db_session.flush()

    section = SectionDraft(
        generation_run_id=run.id,
        section_key="overview",
        content="We serve 3 markets.",
        sources=[{"source_type": "internal", "title": "Doc", "ref": "d1", "is_latest_version": True, "excerpt": "x"}],
    )
    db_session.add(section)
    await db_session.flush()
    return project, section, provider


@pytest.mark.asyncio
async def test_verify_sections_persists_all_four_agent_results(db_session):
    project, section, provider = await _seed(db_session)

    with patch(
        "app.services.llm.connector.complete_json", new=AsyncMock(return_value=_EMPTY_LLM_RESPONSE)
    ):
        await verify_sections(db_session, [section], {"overview": []}, provider)

    composite, degraded, results = await composite_for_section(db_session, section.id)
    agent_types = {r.agent_type for r in results}
    assert agent_types == {a.value for a in VerificationAgentType}
    assert composite == 100.0
    assert degraded is False


@pytest.mark.asyncio
async def test_verify_sections_degrades_gracefully_on_agent_failure(db_session):
    project, section, provider = await _seed(db_session)
    # A second section makes the consistency agent actually call the LLM
    # (a lone section short-circuits it), and a required field makes
    # completeness call it too - so all three LLM-backed agents fail here.
    second = SectionDraft(
        generation_run_id=section.generation_run_id, section_key="goals", content="Goal text."
    )
    db_session.add(second)
    await db_session.flush()

    async def _boom(*args, **kwargs):
        raise RuntimeError("provider unreachable")

    with patch("app.services.llm.connector.complete_json", new=AsyncMock(side_effect=_boom)):
        await verify_sections(
            db_session,
            [section, second],
            {"overview": [{"name": "impact_table", "type": "table"}], "goals": []},
            provider,
        )

    composite, degraded, results = await composite_for_section(db_session, section.id)
    # grounding/completeness/consistency all fail (LLM-backed); freshness succeeds (pure).
    failed = [r for r in results if not r.succeeded]
    succeeded = [r for r in results if r.succeeded]
    assert len(failed) == 3
    assert len(succeeded) == 1
    assert succeeded[0].agent_type == VerificationAgentType.FRESHNESS.value
    assert composite == 100.0  # only freshness succeeded, and it scored 100
    assert degraded is True


@pytest.mark.asyncio
async def test_composite_for_section_with_no_results_returns_none(db_session):
    _, section, _ = await _seed(db_session)
    composite, degraded, results = await composite_for_section(db_session, section.id)
    assert composite is None
    assert degraded is True
    assert results == []


def test_pick_verifier_prefers_project_arbiter():
    arbiter = ModelProviderConfig(id=uuid.uuid4(), name="Arbiter", litellm_model="a/b")
    other = ModelProviderConfig(id=uuid.uuid4(), name="Other", litellm_model="c/d")
    project = Project(name="P", template_id=uuid.uuid4(), arbiter_provider_id=arbiter.id, provider_ids=[])
    assert pick_verifier(project, [other, arbiter]) is arbiter


def test_pick_verifier_falls_back_to_verification_capable():
    capable = ModelProviderConfig(id=uuid.uuid4(), name="Capable", litellm_model="a/b", is_verification_capable=True)
    not_capable = ModelProviderConfig(id=uuid.uuid4(), name="NotCapable", litellm_model="c/d", is_verification_capable=False)
    project = Project(name="P", template_id=uuid.uuid4(), arbiter_provider_id=None, provider_ids=[])
    assert pick_verifier(project, [not_capable, capable]) is capable
