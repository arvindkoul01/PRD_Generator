import uuid

from pydantic import BaseModel

from app.models.enums import ReconciliationStrategy


class ProjectCreate(BaseModel):
    name: str
    template_id: uuid.UUID
    retrieval_scope_tags: list[str] = []
    reconciliation_strategy: ReconciliationStrategy = ReconciliationStrategy.ARBITRATION
    provider_ids: list[uuid.UUID]
    arbiter_provider_id: uuid.UUID | None = None


class ProjectRead(BaseModel):
    id: uuid.UUID
    name: str
    template_id: uuid.UUID
    retrieval_scope_tags: list[str]
    reconciliation_strategy: str
    provider_ids: list[uuid.UUID]
    arbiter_provider_id: uuid.UUID | None

    model_config = {"from_attributes": True}
