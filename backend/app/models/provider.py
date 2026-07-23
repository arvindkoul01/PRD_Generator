from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPKMixin


class ModelProviderConfig(Base, UUIDPKMixin, TimestampMixin):
    """A user-configured LLM connection: any provider LiteLLM can reach.

    No hardcoded provider list (PRD 6.3) - `litellm_model` follows LiteLLM's
    `provider/model` naming convention (e.g. "anthropic/claude-sonnet-5",
    "openai/gpt-4o", "ollama/llama3", or a custom OpenAI-compatible
    `api_base` for self-hosted models).
    """

    __tablename__ = "model_provider_configs"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    litellm_model: Mapped[str] = mapped_column(String(255), nullable=False)
    api_base: Mapped[str | None] = mapped_column(String(500), nullable=True)
    encrypted_api_key: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verification_capable: Mapped[bool] = mapped_column(Boolean, default=True)
