"""Consistency Agent (PRD 6.4): do sections contradict each other?

Unlike the other three agents this one is inherently cross-section, so it
runs once per generation run against every section's current content and
distributes a penalty back to each section named in a contradiction.
"""

from app.models.provider import ModelProviderConfig
from app.services.llm import connector
from app.services.verification.base import VerificationOutcome

_PROMPT = """You are auditing a full PRD draft for internal contradictions between sections - \
conflicting numbers, scope statements, terminology, or requirements that disagree with stated \
assumptions elsewhere in the document.

Return ONLY a JSON object:
{{
  "contradictions": [
    {{"section_a": "<section key>", "section_b": "<section key>", "issue": "<what conflicts>"}}
  ]
}}
If you find none, return {{"contradictions": []}}.

Sections:
{sections}
"""

_PENALTY_PER_CONTRADICTION = 25.0


def _format_sections(sections: list[tuple[str, str]]) -> str:
    return "\n\n".join(f"[{key}]\n{content}" for key, content in sections)


async def run(
    provider: ModelProviderConfig, sections: list[tuple[str, str]]
) -> dict[str, VerificationOutcome]:
    keys = [key for key, _ in sections]
    if len(sections) < 2:
        return {key: VerificationOutcome(score=100.0, details={"contradictions": []}) for key in keys}

    prompt = _PROMPT.format(sections=_format_sections(sections))
    result = await connector.complete_json(provider, [{"role": "user", "content": prompt}])
    contradictions = result.get("contradictions", [])

    per_section: dict[str, list[dict]] = {key: [] for key in keys}
    for c in contradictions:
        for side_key in ("section_a", "section_b"):
            section_key = c.get(side_key)
            if section_key in per_section:
                per_section[section_key].append(c)

    return {
        key: VerificationOutcome(
            score=max(0.0, 100.0 - _PENALTY_PER_CONTRADICTION * len(flagged)),
            details={"contradictions": flagged},
        )
        for key, flagged in per_section.items()
    }
