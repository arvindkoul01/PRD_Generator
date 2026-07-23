"""Completeness Agent (PRD 6.4): does the draft satisfy the template's required fields?"""

from app.models.provider import ModelProviderConfig
from app.services.llm import connector
from app.services.verification.base import VerificationOutcome

_PROMPT = """You are checking whether a PRD section satisfies its template's required structured \
fields (e.g. a table, an RBAC/permission matrix, a RACI chart).

Required fields for this section:
{required_fields}

Section text:
{content}

Return ONLY a JSON object:
{{
  "gaps": [
    {{"field": "<required field name>", "present": false, "reason": "<why it's missing/incomplete>"}}
  ]
}}
Only list fields that are MISSING or clearly incomplete. If everything required is present, return \
{{"gaps": []}}.
"""


async def run(
    provider: ModelProviderConfig, content: str, required_fields: list[dict]
) -> VerificationOutcome:
    if not required_fields:
        return VerificationOutcome(score=100.0, details={"gaps": []})

    prompt = _PROMPT.format(required_fields=required_fields, content=content or "(empty section)")
    result = await connector.complete_json(provider, [{"role": "user", "content": prompt}])
    gaps = result.get("gaps", [])

    score = 100.0 * max(0, (len(required_fields) - len(gaps))) / len(required_fields)
    return VerificationOutcome(score=score, details={"gaps": gaps})
