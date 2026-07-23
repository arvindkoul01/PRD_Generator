import json
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.document import Document
from app.schemas.document import DocumentIngestMeta, DocumentRead
from app.services.rag import ingestion, vectorstore

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/ingest", response_model=DocumentRead, status_code=201)
async def ingest_document(
    file: UploadFile = File(...),
    meta: str = Form(..., description="JSON-encoded DocumentIngestMeta"),
    db: AsyncSession = Depends(get_db),
):
    try:
        parsed_meta = DocumentIngestMeta(**json.loads(meta))
    except (json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=f"Invalid meta payload: {exc}") from exc

    raw_bytes = await file.read()
    try:
        text = ingestion.extract_text(file.filename or "upload.txt", raw_bytes)
    except ingestion.UnsupportedDocumentType as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    document = Document(
        title=parsed_meta.title,
        doc_type=parsed_meta.doc_type,
        source_type=parsed_meta.source_type.value,
        product_line_tags=parsed_meta.product_line_tags,
        version=parsed_meta.version,
        supersedes_document_id=str(parsed_meta.supersedes_document_id)
        if parsed_meta.supersedes_document_id
        else None,
        source_uri=parsed_meta.source_uri,
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)

    await ingestion.ingest_document(document, text)
    return document


@router.get("", response_model=list[DocumentRead])
async def list_documents(
    product_line: str | None = None, latest_only: bool = True, db: AsyncSession = Depends(get_db)
):
    stmt = select(Document)
    if latest_only:
        stmt = stmt.where(Document.is_latest_version.is_(True))
    result = await db.execute(stmt)
    documents = list(result.scalars().all())
    if product_line:
        # Filtered in Python rather than via a JSON-column SQL operator to
        # stay portable across the Postgres/SQLite backends this app targets.
        documents = [d for d in documents if product_line in d.product_line_tags]
    return documents


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    document = await db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    await vectorstore.delete_document_chunks(document_id)
    await db.delete(document)
    await db.commit()
