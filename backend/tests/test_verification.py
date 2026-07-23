import uuid
from unittest.mock import AsyncMock, patch

import pytest

from app.models.provider import ModelProviderConfig
from app.services.verification import completeness, consistency, freshness, grounding


def _provider():
    return ModelProviderConfig(id=uuid.uuid4(), name="Verifier", litellm_model="openai/gpt-4o")


@pytest.mark.asyncio
async def test_grounding_scores_by_claim_support_mix():
    content = "We serve 3 markets and are the market leader."
    sources = [{"source_type": "internal", "title": "GTM Deck", "excerpt": "We serve 3 markets."}]
    llm_response = {
        "claims": [
            {"claim": "We serve 3 markets", "support": "grounded"},
            {"claim": "We are the market leader", "support": "unsupported"},
        ]
    }
    with patch(
        "app.services.verification.grounding.connector.complete_json",
        new=AsyncMock(return_value=llm_response),
    ):
        outcome = await grounding.run(_provider(), content, sources)

    assert outcome.score == 50.0
    assert outcome.succeeded is True
    assert len(outcome.details["claims"]) == 2


@pytest.mark.asyncio
async def test_grounding_empty_section_is_trivially_perfect():
    outcome = await grounding.run(_provider(), "", [])
    assert outcome.score == 100.0


@pytest.mark.asyncio
async def test_completeness_penalizes_missing_required_fields():
    required_fields = [{"name": "rbac_matrix", "type": "table"}, {"name": "raci", "type": "table"}]
    llm_response = {"gaps": [{"field": "rbac_matrix", "present": False, "reason": "no table found"}]}
    with patch(
        "app.services.verification.completeness.connector.complete_json",
        new=AsyncMock(return_value=llm_response),
    ):
        outcome = await completeness.run(_provider(), "some content", required_fields)

    assert outcome.score == 50.0
    assert outcome.details["gaps"][0]["field"] == "rbac_matrix"


@pytest.mark.asyncio
async def test_completeness_no_required_fields_is_perfect():
    outcome = await completeness.run(_provider(), "content", [])
    assert outcome.score == 100.0


@pytest.mark.asyncio
async def test_consistency_distributes_penalty_to_named_sections():
    sections = [("overview", "We support 100 users."), ("scale", "We support 1000 users.")]
    llm_response = {
        "contradictions": [
            {"section_a": "overview", "section_b": "scale", "issue": "conflicting user counts"}
        ]
    }
    with patch(
        "app.services.verification.consistency.connector.complete_json",
        new=AsyncMock(return_value=llm_response),
    ):
        outcomes = await consistency.run(_provider(), sections)

    assert outcomes["overview"].score == 75.0
    assert outcomes["scale"].score == 75.0
    assert len(outcomes["overview"].details["contradictions"]) == 1


@pytest.mark.asyncio
async def test_consistency_single_section_skips_llm_call():
    with patch("app.services.verification.consistency.connector.complete_json") as mocked:
        outcomes = await consistency.run(_provider(), [("only", "content")])
    mocked.assert_not_called()
    assert outcomes["only"].score == 100.0


@pytest.mark.asyncio
async def test_freshness_flags_stale_internal_sources_without_any_llm_call():
    sources = [
        {"source_type": "internal", "title": "Old Doc", "ref": "doc-1", "is_latest_version": False},
        {"source_type": "internal", "title": "New Doc", "ref": "doc-2", "is_latest_version": True},
        {"source_type": "external", "title": "Competitor site", "ref": "https://example.com"},
    ]
    outcome = await freshness.run(sources)

    assert outcome.score == 50.0
    assert outcome.details["stale_sources"] == [{"title": "Old Doc", "ref": "doc-1"}]


@pytest.mark.asyncio
async def test_freshness_no_internal_sources_is_perfect():
    outcome = await freshness.run([{"source_type": "external", "title": "x", "ref": "y"}])
    assert outcome.score == 100.0
