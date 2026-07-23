import uuid

from pydantic import BaseModel

from app.models.enums import SourceType


class DocumentIngestMeta(BaseModel):
    title: str
    doc_type: str
    source_type: SourceType = SourceType.INTERNAL
    product_line_tags: list[str] = []
    version: str = "1.0"
    supersedes_document_id: uuid.UUID | None = None
    source_uri: str | None = None


class DocumentRead(BaseModel):
    id: uuid.UUID
    title: str
    doc_type: str
    source_type: str
    product_line_tags: list[str]
    version: str
    is_latest_version: bool
    source_uri: str | None

    model_config = {"from_attributes": True}
