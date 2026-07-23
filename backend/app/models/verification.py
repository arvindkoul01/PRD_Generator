import uuid

from sqlalchemy import JSON, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, GUID, TimestampMixin, UUIDPKMixin


class VerificationResult(Base, UUIDPKMixin, TimestampMixin):
    """One verification agent's judgment of one section draft (PRD 6.4).

    Runs automatically post-generation and again on every manual edit, so
    `section_draft_id` + `agent_type` is effectively upserted per pass -
    callers should replace the prior row for that pair rather than append.
    """

    __tablename__ = "verification_results"

    section_draft_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("section_drafts.id"), nullable=False
    )
    agent_type: Mapped[str] = mapped_column(String(50), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    succeeded: Mapped[bool] = mapped_column(default=True)
    details: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
