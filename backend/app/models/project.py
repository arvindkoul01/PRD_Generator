import uuid

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, GUID, TimestampMixin, UUIDPKMixin
from app.models.enums import ReconciliationStrategy


class Project(Base, UUIDPKMixin, TimestampMixin):
    """A single PRD-in-progress: one template instantiation + its RAG scope."""

    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    template_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("templates.id"), nullable=False
    )

    # Restricts RAG retrieval to specific internal doc tags/product lines (PRD 6.1).
    retrieval_scope_tags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    reconciliation_strategy: Mapped[str] = mapped_column(
        String(50), default=ReconciliationStrategy.ARBITRATION.value
    )

    # Ordered list of ModelProviderConfig ids fanned out to per section (PRD 6.3).
    provider_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    # Provider id used as the arbiter when reconciliation_strategy == arbitration.
    arbiter_provider_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("model_provider_configs.id"), nullable=True
    )
