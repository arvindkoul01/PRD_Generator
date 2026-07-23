"""Freshness Agent (PRD 6.4): are cited internal docs the latest version?

Internal doc freshness is a deterministic check against the vector store's
`is_latest_version` flag (set by app.services.rag.ingestion when a newer
version supersedes an older one) - no LLM call needed, which also means
this agent can never itself be a source of hallucination.

External-source recency is out of scope until Phase 4 (PRD 12) wires in
live external retrieval with real publish dates; today's Phase 1/2/3 scope
has no external sources to check, so they're treated as always-fresh here.
"""

from app.services.verification.base import VerificationOutcome


async def run(sources: list[dict]) -> VerificationOutcome:
    internal_sources = [s for s in sources if s.get("source_type") == "internal"]
    if not internal_sources:
        return VerificationOutcome(score=100.0, details={"stale_sources": []})

    stale = [s for s in internal_sources if not s.get("is_latest_version", True)]
    score = 100.0 * (len(internal_sources) - len(stale)) / len(internal_sources)
    return VerificationOutcome(
        score=score,
        details={"stale_sources": [{"title": s["title"], "ref": s["ref"]} for s in stale]},
    )
