import uuid

from pydantic import BaseModel

from app.schemas.generation import SectionDraftRead


class VerificationResultRead(BaseModel):
    id: uuid.UUID
    section_draft_id: uuid.UUID
    agent_type: str
    score: float
    succeeded: bool
    details: dict

    model_config = {"from_attributes": True}


class SectionReview(BaseModel):
    """Composite view used by the review workspace (PRD 6.5)."""

    section: SectionDraftRead
    verification_results: list[VerificationResultRead]
    composite_score: float | None
    degraded: bool = False
