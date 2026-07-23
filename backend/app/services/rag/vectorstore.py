"""Qdrant wrapper.

A single collection holds every internal-doc chunk; product-line isolation
(PRD NFR "Data isolation") is enforced as a query-time payload filter here,
not a UI-level display filter, so it can't be bypassed by calling the
retrieval function directly.
"""

import uuid
from dataclasses import dataclass
from functools import lru_cache

from qdrant_client import AsyncQdrantClient, models

from app.core.config import get_settings

COLLECTION_NAME_SUFFIX = "chunks"


@lru_cache
def get_client() -> AsyncQdrantClient:
    settings = get_settings()
    return AsyncQdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)


def collection_name() -> str:
    return f"{get_settings().qdrant_collection_prefix}_{COLLECTION_NAME_SUFFIX}"


async def ensure_collection() -> None:
    client = get_client()
    name = collection_name()
    if await client.collection_exists(name):
        return
    settings = get_settings()
    await client.create_collection(
        collection_name=name,
        vectors_config=models.VectorParams(
            size=settings.embedding_dimensions, distance=models.Distance.COSINE
        ),
    )


@dataclass
class ChunkPayload:
    document_id: uuid.UUID
    title: str
    doc_type: str
    source_type: str
    product_line_tags: list[str]
    version: str
    is_latest_version: bool
    source_uri: str | None
    chunk_index: int
    text: str


async def upsert_chunks(chunk_ids: list[uuid.UUID], vectors: list[list[float]], payloads: list[ChunkPayload]) -> None:
    client = get_client()
    await ensure_collection()
    points = [
        models.PointStruct(
            id=str(chunk_id),
            vector=vector,
            payload={
                "document_id": str(payload.document_id),
                "title": payload.title,
                "doc_type": payload.doc_type,
                "source_type": payload.source_type,
                "product_line_tags": payload.product_line_tags,
                "version": payload.version,
                "is_latest_version": payload.is_latest_version,
                "source_uri": payload.source_uri,
                "chunk_index": payload.chunk_index,
                "text": payload.text,
            },
        )
        for chunk_id, vector, payload in zip(chunk_ids, vectors, payloads, strict=True)
    ]
    await client.upsert(collection_name=collection_name(), points=points)


async def mark_document_stale(document_id: uuid.UUID) -> None:
    """Flip is_latest_version=False on every chunk of a superseded document."""
    client = get_client()
    await client.set_payload(
        collection_name=collection_name(),
        payload={"is_latest_version": False},
        points=models.Filter(
            must=[models.FieldCondition(key="document_id", match=models.MatchValue(value=str(document_id)))]
        ),
    )


async def delete_document_chunks(document_id: uuid.UUID) -> None:
    client = get_client()
    await client.delete(
        collection_name=collection_name(),
        points_selector=models.Filter(
            must=[models.FieldCondition(key="document_id", match=models.MatchValue(value=str(document_id)))]
        ),
    )


async def search(
    query_vector: list[float],
    *,
    scope_tags: list[str] | None,
    limit: int = 8,
    latest_only: bool = True,
    include_external: bool = True,
) -> list[dict]:
    must: list[models.Condition] = []
    if latest_only:
        must.append(models.FieldCondition(key="is_latest_version", match=models.MatchValue(value=True)))
    if scope_tags:
        should = [
            models.FieldCondition(key="product_line_tags", match=models.MatchValue(value=tag))
            for tag in scope_tags
        ]
        if include_external:
            should.append(
                models.FieldCondition(key="source_type", match=models.MatchValue(value="external"))
            )
        must.append(models.Filter(should=should))

    client = get_client()
    if not await client.collection_exists(collection_name()):
        return []

    results = await client.query_points(
        collection_name=collection_name(),
        query=query_vector,
        query_filter=models.Filter(must=must) if must else None,
        limit=limit,
        with_payload=True,
    )
    return [{"score": point.score, **(point.payload or {})} for point in results.points]
