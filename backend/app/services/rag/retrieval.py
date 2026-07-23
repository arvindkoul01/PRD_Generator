from dataclasses import dataclass

from app.core.config import get_settings
from app.services.llm import connector
from app.services.rag import vectorstore


@dataclass
class RetrievedChunk:
    source_type: str
    title: str
    ref: str
    excerpt: str
    score: float
    is_latest_version: bool = True


async def retrieve(query: str, *, scope_tags: list[str], limit: int = 8) -> list[RetrievedChunk]:
    """Retrieve internal-doc chunks scoped to a project's tags (PRD 6.1).

    External retrieval (live web search/fetch) is a separate source class
    per the PRD and is deliberately not wired here - it lands in Phase 4
    (PRD 12) as its own tagged tool rather than living in this vector search
    path, so internal/external stay structurally distinct end to end.
    """
    settings = get_settings()
    query_vector = (await connector.embed(settings.embedding_model, [query]))[0]
    hits = await vectorstore.search(query_vector, scope_tags=scope_tags, limit=limit)
    return [
        RetrievedChunk(
            source_type=hit["source_type"],
            title=hit["title"],
            ref=hit.get("source_uri") or hit["document_id"],
            excerpt=hit["text"],
            score=hit["score"],
            is_latest_version=hit.get("is_latest_version", True),
        )
        for hit in hits
    ]
