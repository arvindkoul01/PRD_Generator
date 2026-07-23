import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import encrypt_secret
from app.models.provider import ModelProviderConfig
from app.schemas.provider import ProviderCreate, ProviderUpdate


async def create_provider(db: AsyncSession, payload: ProviderCreate) -> ModelProviderConfig:
    provider = ModelProviderConfig(
        name=payload.name,
        litellm_model=payload.litellm_model,
        api_base=payload.api_base,
        encrypted_api_key=encrypt_secret(payload.api_key) if payload.api_key else None,
        is_verification_capable=payload.is_verification_capable,
    )
    db.add(provider)
    await db.commit()
    await db.refresh(provider)
    return provider


async def list_providers(db: AsyncSession, *, active_only: bool = False) -> list[ModelProviderConfig]:
    stmt = select(ModelProviderConfig)
    if active_only:
        stmt = stmt.where(ModelProviderConfig.is_active.is_(True))
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_provider(db: AsyncSession, provider_id: uuid.UUID) -> ModelProviderConfig | None:
    return await db.get(ModelProviderConfig, provider_id)


async def get_providers_by_ids(
    db: AsyncSession, provider_ids: list[uuid.UUID]
) -> list[ModelProviderConfig]:
    if not provider_ids:
        return []
    stmt = select(ModelProviderConfig).where(ModelProviderConfig.id.in_(provider_ids))
    result = await db.execute(stmt)
    by_id = {p.id: p for p in result.scalars().all()}
    return [by_id[pid] for pid in provider_ids if pid in by_id]


async def update_provider(
    db: AsyncSession, provider: ModelProviderConfig, payload: ProviderUpdate
) -> ModelProviderConfig:
    data = payload.model_dump(exclude_unset=True, exclude={"api_key"})
    for field, value in data.items():
        setattr(provider, field, value)
    if payload.api_key is not None:
        provider.encrypted_api_key = encrypt_secret(payload.api_key)
    await db.commit()
    await db.refresh(provider)
    return provider


async def delete_provider(db: AsyncSession, provider: ModelProviderConfig) -> None:
    await db.delete(provider)
    await db.commit()
