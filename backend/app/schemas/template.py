import uuid

from pydantic import BaseModel, Field


class RequiredField(BaseModel):
    name: str
    type: str = Field(description='e.g. "table", "rbac_matrix", "text", "list"')
    description: str | None = None


class TemplateSection(BaseModel):
    key: str = Field(description="Stable identifier used across regenerations/edits")
    title: str
    intent: str = Field(description="Prompt guidance: what this section should contain")
    required_fields: list[RequiredField] = Field(default_factory=list)
    order: int = 0


class TemplateCreate(BaseModel):
    name: str
    product_line: str | None = None
    version: str = "1.0"
    description: str | None = None
    sections: list[TemplateSection]


class TemplateUpdate(BaseModel):
    name: str | None = None
    product_line: str | None = None
    version: str | None = None
    description: str | None = None
    sections: list[TemplateSection] | None = None


class TemplateRead(BaseModel):
    id: uuid.UUID
    name: str
    product_line: str | None
    version: str
    description: str | None
    sections: list[TemplateSection]

    model_config = {"from_attributes": True}
