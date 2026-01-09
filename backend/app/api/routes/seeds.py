from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import SeedMailboxCreate, SeedMailboxOut
from app.infrastructure.database.models import SeedMailbox
from app.infrastructure.database.session import get_session

router = APIRouter()


@router.get("", response_model=list[SeedMailboxOut])
async def list_seeds(session: AsyncSession = Depends(get_session)) -> list[SeedMailboxOut]:
    rows = (await session.execute(select(SeedMailbox).order_by(SeedMailbox.created_at.desc()))).scalars().all()
    return [
        SeedMailboxOut(
            id=r.id,
            email=r.email,
            is_active=r.is_active,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in rows
    ]


@router.post("", response_model=SeedMailboxOut)
async def create_seed(payload: SeedMailboxCreate, session: AsyncSession = Depends(get_session)) -> SeedMailboxOut:
    existing = await session.scalar(select(SeedMailbox).where(SeedMailbox.email == str(payload.email)))
    if existing:
        raise HTTPException(status_code=409, detail="Seed mailbox already exists")

    row = SeedMailbox(email=str(payload.email), is_active=payload.is_active)
    session.add(row)
    await session.commit()
    await session.refresh(row)

    return SeedMailboxOut(
        id=row.id,
        email=row.email,
        is_active=row.is_active,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )

