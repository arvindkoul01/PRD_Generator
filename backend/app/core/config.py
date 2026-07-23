from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "PRD Generator"
    environment: str = Field(default="development")
    debug: bool = Field(default=False)

    database_url: str = Field(
        default="postgresql+asyncpg://prd_generator:prd_generator@localhost:5432/prd_generator"
    )

    qdrant_url: str = Field(default="http://localhost:6333")
    qdrant_api_key: str | None = Field(default=None)
    qdrant_collection_prefix: str = Field(default="prd_generator")

    embedding_model: str = Field(default="text-embedding-3-small")
    embedding_dimensions: int = Field(default=1536)

    # Fernet key used to encrypt BYO LLM provider API keys at rest.
    # Generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    secret_encryption_key: str = Field(default="")

    cors_allow_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    max_chunk_tokens: int = Field(default=500)
    chunk_overlap_tokens: int = Field(default=50)

    default_generation_timeout_seconds: int = Field(default=120)


@lru_cache
def get_settings() -> Settings:
    return Settings()
