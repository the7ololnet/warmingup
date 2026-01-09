from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import StatsOverviewOut
from app.infrastructure.database.models import ActivityLog, EmailAccount, WarmupPlan
from app.infrastructure.database.session import get_session

router = APIRouter()


@router.get("/overview", response_model=StatsOverviewOut)
async def get_overview(session: AsyncSession = Depends(get_session)) -> StatsOverviewOut:
    since = datetime.utcnow() - timedelta(hours=24)

    sent_24h = await session.scalar(
        select(func.count(ActivityLog.id)).where(ActivityLog.action == "sent", ActivityLog.created_at >= since)
    )
    sent_24h = int(sent_24h or 0)

    inbox_24h = await session.scalar(
        select(func.count(ActivityLog.id)).where(ActivityLog.action == "inbox", ActivityLog.created_at >= since)
    )
    inbox_24h = int(inbox_24h or 0)

    inbox_rate = float(inbox_24h / sent_24h) if sent_24h > 0 else 0.0

    health_score = await session.scalar(select(func.avg(WarmupPlan.score)).where(WarmupPlan.is_active.is_(True)))
    health_score = float(health_score or 0.0)

    active_accounts = await session.scalar(select(func.count(EmailAccount.id)).where(EmailAccount.is_active.is_(True)))
    active_accounts = int(active_accounts or 0)

    return StatsOverviewOut(
        sent_24h=sent_24h,
        inbox_rate_24h=float(inbox_rate),
        health_score=float(health_score),
        active_accounts=active_accounts,
    )

