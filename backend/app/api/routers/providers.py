import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.provider import ProviderCreate, ProviderRead, ProviderUpdate
from app.services.llm import registry

router = APIRouter(prefix="/providers", tags=["providers"])


@router.post("", response_model=ProviderRead, status_code=201)
async def create_provider(payload: ProviderCreate, db: AsyncSession = Depends(get_db)):
    return await registry.create_provider(db, payload)


@router.get("", response_model=list[ProviderRead])
async def list_providers(active_only: bool = False, db: AsyncSession = Depends(get_db)):
    return await registry.list_providers(db, active_only=active_only)


@router.patch("/{provider_id}", response_model=ProviderRead)
async def update_provider(
    provider_id: uuid.UUID, payload: ProviderUpdate, db: AsyncSession = Depends(get_db)
):
    provider = await registry.get_provider(db, provider_id)
    if provider is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    return await registry.update_provider(db, provider, payload)


@router.delete("/{provider_id}", status_code=204)
async def delete_provider(provider_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    provider = await registry.get_provider(db, provider_id)
    if provider is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    await registry.delete_provider(db, provider)
