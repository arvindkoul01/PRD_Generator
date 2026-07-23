import uuid

from pydantic import BaseModel


class GenerationRunRead(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    status: str
    error_message: str | None

    model_config = {"from_attributes": True}


class ModelOutput(BaseModel):
    provider_id: uuid.UUID
    provider_name: str
    content: str


class ReviewFlag(BaseModel):
    """A review-only marker surfaced in the workspace, never in the export.

    kind="disagreement": models produced contradictory statements (arbitration).
    kind="single_source": a statement only one model produced (consensus).
    """

    kind: str
    statement: str
    competing_statement: str | None = None
    providers: list[str]


class SourceRef(BaseModel):
    source_type: str
    title: str
    ref: str
    excerpt: str
    is_latest_version: bool = True


class SectionDraftRead(BaseModel):
    id: uuid.UUID
    generation_run_id: uuid.UUID
    section_key: str
    section_order: int
    content: str
    is_manually_edited: bool
    model_outputs: list[ModelOutput]
    disagreement_flags: list[ReviewFlag]
    sources: list[SourceRef]

    model_config = {"from_attributes": True}


class SectionEdit(BaseModel):
    content: str
