import uuid

from pydantic import BaseModel


class ProviderCreate(BaseModel):
    name: str
    litellm_model: str
    api_base: str | None = None
    api_key: str | None = None
    is_verification_capable: bool = True


class ProviderUpdate(BaseModel):
    name: str | None = None
    litellm_model: str | None = None
    api_base: str | None = None
    api_key: str | None = None
    is_active: bool | None = None
    is_verification_capable: bool | None = None


class ProviderRead(BaseModel):
    id: uuid.UUID
    name: str
    litellm_model: str
    api_base: str | None
    is_active: bool
    is_verification_capable: bool

    model_config = {"from_attributes": True}
