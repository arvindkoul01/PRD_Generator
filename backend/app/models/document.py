from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPKMixin
from app.models.enums import SourceType


class Document(Base, UUIDPKMixin, TimestampMixin):
    """Metadata for an ingested internal corpus document.

    Chunk text + embeddings live in the vector store (Qdrant); this row is
    the system of record for freshness/versioning and product-line tagging
    used to enforce retrieval-scope isolation (PRD 6.1 / NFR "Data isolation").
    """

    __tablename__ = "documents"

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    doc_type: Mapped[str] = mapped_column(String(100), nullable=False)
    source_type: Mapped[str] = mapped_column(String(20), default=SourceType.INTERNAL.value)
    product_line_tags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    version: Mapped[str] = mapped_column(String(50), default="1.0")
    is_latest_version: Mapped[bool] = mapped_column(default=True)
    supersedes_document_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source_uri: Mapped[str | None] = mapped_column(String(1000), nullable=True)
