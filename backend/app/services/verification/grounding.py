"""Grounding Agent (PRD 6.4): is every specific claim traceable to a source?"""

from app.models.provider import ModelProviderConfig
from app.services.llm import connector
from app.services.verification.base import VerificationOutcome

_SUPPORT_SCORES = {"grounded": 100, "partially_grounded": 50, "unsupported": 0}

_PROMPT = """You are auditing a PRD section for factual grounding. Extract every specific, checkable \
claim (numbers, competitor facts, standards references, named constraints) from the section text and \
judge whether it is supported by the provided sources.

Return ONLY a JSON object:
{{
  "claims": [
    {{"claim": "<the specific claim, verbatim or close to it>", "support": "grounded" | \
"partially_grounded" | "unsupported"}}
  ]
}}
If the section makes no specific checkable claims, return {{"claims": []}}.

Section text:
{content}

Sources:
{sources}
"""


def _format_sources(sources: list[dict]) -> str:
    if not sources:
        return "(no sources were retrieved for this section)"
    return "\n\n".join(f"[{s['source_type'].upper()} | {s['title']}]\n{s['excerpt']}" for s in sources)


async def run(provider: ModelProviderConfig, content: str, sources: list[dict]) -> VerificationOutcome:
    if not content.strip():
        return VerificationOutcome(score=100.0, details={"claims": []})

    prompt = _PROMPT.format(content=content, sources=_format_sources(sources))
    result = await connector.complete_json(provider, [{"role": "user", "content": prompt}])
    claims = result.get("claims", [])

    if not claims:
        return VerificationOutcome(score=100.0, details={"claims": []})

    total = sum(_SUPPORT_SCORES.get(c.get("support", "unsupported"), 0) for c in claims)
    score = total / len(claims)
    return VerificationOutcome(score=score, details={"claims": claims})
