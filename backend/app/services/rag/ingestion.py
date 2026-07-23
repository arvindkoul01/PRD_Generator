import io
import uuid

from docx import Document as DocxDocument

from app.core.config import get_settings
from app.models.document import Document
from app.services.llm import connector
from app.services.rag import vectorstore
from app.services.rag.chunking import chunk_text


class UnsupportedDocumentType(ValueError):
    pass


def extract_text(filename: str, raw_bytes: bytes) -> str:
    """Extract plain text from an uploaded file.

    Phase 1 supports .txt/.md directly and .docx via python-docx (already a
    dependency for export). PDF/other formats are PRD 10's "unstructured.io
    or custom chunker" line item - swap this function's body for that
    library later without touching ingestion/chunking/retrieval.
    """
    lower = filename.lower()
    if lower.endswith((".txt", ".md", ".markdown")):
        return raw_bytes.decode("utf-8", errors="replace")
    if lower.endswith(".docx"):
        doc = DocxDocument(io.BytesIO(raw_bytes))
        return "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())
    raise UnsupportedDocumentType(
        f"Unsupported file type for {filename!r}. Supported: .txt, .md, .docx"
    )


async def ingest_document(document: Document, raw_text: str) -> int:
    """Chunk, embed, and index one document's text. Returns chunk count.

    If `document.supersedes_document_id` is set, the prior version's chunks
    are flipped to `is_latest_version=False` so retrieval only ever
    surfaces the newest version by default (PRD 6.1 "Freshness handling").
    """
    settings = get_settings()
    chunks = chunk_text(
        raw_text, max_tokens=settings.max_chunk_tokens, overlap_tokens=settings.chunk_overlap_tokens
    )
    if not chunks:
        return 0

    vectors = await connector.embed(settings.embedding_model, [c.text for c in chunks])

    chunk_ids = [uuid.uuid4() for _ in chunks]
    payloads = [
        vectorstore.ChunkPayload(
            document_id=document.id,
            title=document.title,
            doc_type=document.doc_type,
            source_type=document.source_type,
            product_line_tags=document.product_line_tags,
            version=document.version,
            is_latest_version=document.is_latest_version,
            source_uri=document.source_uri,
            chunk_index=c.index,
            text=c.text,
        )
        for c in chunks
    ]
    await vectorstore.upsert_chunks(chunk_ids, vectors, payloads)

    if document.supersedes_document_id:
        await vectorstore.mark_document_stale(uuid.UUID(document.supersedes_document_id))

    return len(chunks)
