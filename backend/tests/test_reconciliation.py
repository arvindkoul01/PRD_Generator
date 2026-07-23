import uuid
from unittest.mock import AsyncMock, patch

import pytest

from app.models.enums import ReconciliationStrategy
from app.models.provider import ModelProviderConfig
from app.services.orchestration.reconciliation import reconcile


def _provider(name="Arbiter"):
    return ModelProviderConfig(id=uuid.uuid4(), name=name, litellm_model="anthropic/claude-sonnet-5")


@pytest.mark.asyncio
async def test_manual_strategy_never_calls_a_model():
    drafts = [("Model A", "Draft A content"), ("Model B", "Draft B content")]
    with patch("app.services.orchestration.reconciliation.connector.complete_json") as mocked:
        result = await reconcile(
            ReconciliationStrategy.MANUAL, drafts, arbiter=None, section_title="Overview"
        )
    mocked.assert_not_called()
    assert result.content == ""
    assert result.disagreement_flags == []


@pytest.mark.asyncio
async def test_single_draft_skips_reconciliation_entirely():
    drafts = [("Model A", "Only draft")]
    with patch("app.services.orchestration.reconciliation.connector.complete_json") as mocked:
        result = await reconcile(
            ReconciliationStrategy.ARBITRATION, drafts, arbiter=_provider(), section_title="Overview"
        )
    mocked.assert_not_called()
    assert result.content == ""


@pytest.mark.asyncio
async def test_arbitration_strategy_requires_an_arbiter():
    drafts = [("A", "content a"), ("B", "content b")]
    with pytest.raises(ValueError):
        await reconcile(ReconciliationStrategy.ARBITRATION, drafts, arbiter=None, section_title="Overview")


@pytest.mark.asyncio
async def test_arbitration_surfaces_disagreements_without_silently_resolving():
    drafts = [("Model A", "The API supports 100 requests/sec."), ("Model B", "The API supports 500 requests/sec.")]
    arbiter_response = {
        "merged_content": "The API supports a high request rate (specific number disputed).",
        "disagreements": [
            {
                "statement_a": "100 requests/sec",
                "statement_b": "500 requests/sec",
                "providers": ["Model A", "Model B"],
            }
        ],
    }
    with patch(
        "app.services.orchestration.reconciliation.connector.complete_json",
        new=AsyncMock(return_value=arbiter_response),
    ):
        result = await reconcile(
            ReconciliationStrategy.ARBITRATION, drafts, arbiter=_provider(), section_title="Perf"
        )

    assert result.content == arbiter_response["merged_content"]
    assert len(result.disagreement_flags) == 1
    flag = result.disagreement_flags[0]
    assert flag["kind"] == "disagreement"
    assert flag["providers"] == ["Model A", "Model B"]


@pytest.mark.asyncio
async def test_consensus_strategy_flags_single_source_claims():
    drafts = [("Model A", "We support Matter and Thread."), ("Model B", "We support Matter and Zigbee.")]
    arbiter_response = {
        "merged_content": "We support Matter.",
        "single_source": [
            {"statement": "We support Thread.", "provider": "Model A"},
            {"statement": "We support Zigbee.", "provider": "Model B"},
        ],
    }
    with patch(
        "app.services.orchestration.reconciliation.connector.complete_json",
        new=AsyncMock(return_value=arbiter_response),
    ):
        result = await reconcile(
            ReconciliationStrategy.CONSENSUS, drafts, arbiter=_provider(), section_title="Interop"
        )

    assert result.content == "We support Matter."
    assert len(result.disagreement_flags) == 2
    assert all(f["kind"] == "single_source" for f in result.disagreement_flags)
