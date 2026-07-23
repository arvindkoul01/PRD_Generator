import uuid

from sqlalchemy import JSON, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, GUID, TimestampMixin, UUIDPKMixin
from app.models.enums import GenerationStatus


class GenerationRun(Base, UUIDPKMixin, TimestampMixin):
    """One full section-by-section draft pass over a project's template."""

    __tablename__ = "generation_runs"

    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default=GenerationStatus.PENDING.value)
    error_message: Mapped[str | None] = mapped_column(String(2000), nullable=True)


class SectionDraft(Base, UUIDPKMixin, TimestampMixin):
    """The reconciled, editable content for one template section.

    Auditability (PRD NFR): `model_outputs` retains every raw per-model
    draft and `sources` retains every retrieved chunk used, even though
    none of this is shown in the final export - only in the review panel.
    """

    __tablename__ = "section_drafts"

    generation_run_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("generation_runs.id"), nullable=False
    )
    section_key: Mapped[str] = mapped_column(String(255), nullable=False)
    section_order: Mapped[int] = mapped_column(Integer, default=0)

    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_manually_edited: Mapped[bool] = mapped_column(default=False)

    # Raw per-model output before reconciliation: [{"provider_id", "provider_name", "content"}]
    model_outputs: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    # [{"kind": "disagreement"|"single_source", "statement", "competing_statement", "providers": [...]}]
    disagreement_flags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    # [{"source_type": "internal"|"external", "title", "ref"/"url", "excerpt"}]
    sources: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
