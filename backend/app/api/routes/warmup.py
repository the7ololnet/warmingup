from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import WarmupPlan
from app.infrastructure.database.session import get_session
from app.services.warmup_service import compute_daily_target

router = APIRouter()


@router.get("/daily-targets")
async def preview_daily_targets(session: AsyncSession = Depends(get_session)) -> list[dict]:
    plans = (await session.execute(select(WarmupPlan).where(WarmupPlan.is_active.is_(True)))).scalars().all()
    out: list[dict] = []
    for p in plans:
        out.append(
            {
                "plan_id": str(p.id),
                "account_id": str(p.account_id),
                "target": compute_daily_target(p.min_daily_volume, p.max_daily_volume),
            }
        )
    return out

