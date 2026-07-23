"""Merge N per-model section drafts into one recommended draft (PRD 6.3).

Disagreements between models are never silently resolved - every strategy
either surfaces them as review flags or, for manual mode, defers entirely
to the human.
"""

from dataclasses import dataclass, field

from app.models.enums import ReconciliationStrategy
from app.models.provider import ModelProviderConfig
from app.services.llm import connector

_ARBITRATION_SCHEMA_INSTRUCTIONS = """You are reconciling multiple independent AI drafts of the same \
PRD section into one merged draft. Return ONLY a JSON object of the form:
{
  "merged_content": "<the merged section text>",
  "disagreements": [
    {"statement_a": "<claim from one draft>", "statement_b": "<conflicting claim from another>", \
"providers": ["<provider name>", "<provider name>"]}
  ]
}
Merge non-conflicting content freely. For any factual disagreement between drafts (numbers, scope, \
terminology), do NOT silently pick one - keep the best-supported version in merged_content AND list \
the conflict in "disagreements" so a human can review it. If drafts fully agree, "disagreements" is [].
"""

_CONSENSUS_SCHEMA_INSTRUCTIONS = """You are reconciling multiple independent AI drafts of the same \
PRD section using a CONSENSUS-ONLY strategy. Return ONLY a JSON object of the form:
{
  "merged_content": "<only statements that appear, in substance, in a MAJORITY of the drafts>",
  "single_source": [
    {"statement": "<a specific claim that appeared in only one draft>", "provider": "<provider name>"}
  ]
}
Be conservative: if a specific factual claim (a number, a named constraint, a competitive detail) \
appears in only one draft, exclude it from merged_content and list it under "single_source" instead \
so it's flagged as lower-confidence rather than presented as agreed fact.
"""


@dataclass
class ReconciledSection:
    content: str
    disagreement_flags: list[dict] = field(default_factory=list)


def _format_drafts(drafts: list[tuple[str, str]]) -> str:
    return "\n\n".join(f"--- Draft from {name} ---\n{content}" for name, content in drafts)


async def reconcile(
    strategy: ReconciliationStrategy,
    drafts: list[tuple[str, str]],  # [(provider_name, content), ...]
    *,
    arbiter: ModelProviderConfig | None,
    section_title: str,
) -> ReconciledSection:
    if not drafts:
        return ReconciledSection(content="")

    if len(drafts) == 1 or strategy == ReconciliationStrategy.MANUAL:
        # Manual: defer to the human. Review workspace shows all N raw drafts
        # side-by-side (SectionDraft.model_outputs) for the PM to pick/merge.
        return ReconciledSection(content="")

    if arbiter is None:
        raise ValueError(f"Reconciliation strategy {strategy} requires an arbiter provider")

    if strategy == ReconciliationStrategy.ARBITRATION:
        instructions = _ARBITRATION_SCHEMA_INSTRUCTIONS
    elif strategy == ReconciliationStrategy.CONSENSUS:
        instructions = _CONSENSUS_SCHEMA_INSTRUCTIONS
    else:
        raise ValueError(f"Unknown reconciliation strategy: {strategy}")

    messages = [
        {"role": "system", "content": instructions},
        {
            "role": "user",
            "content": f"Section: {section_title}\n\n{_format_drafts(drafts)}",
        },
    ]
    result = await connector.complete_json(arbiter, messages, temperature=0.0)

    if strategy == ReconciliationStrategy.ARBITRATION:
        flags = [
            {
                "kind": "disagreement",
                "statement": d.get("statement_a", ""),
                "competing_statement": d.get("statement_b"),
                "providers": d.get("providers", []),
            }
            for d in result.get("disagreements", [])
        ]
        return ReconciledSection(content=result.get("merged_content", ""), disagreement_flags=flags)

    flags = [
        {
            "kind": "single_source",
            "statement": s.get("statement", ""),
            "competing_statement": None,
            "providers": [s.get("provider")] if s.get("provider") else [],
        }
        for s in result.get("single_source", [])
    ]
    return ReconciledSection(content=result.get("merged_content", ""), disagreement_flags=flags)
