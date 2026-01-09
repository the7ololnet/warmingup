from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import ActivityLogOut
from app.infrastructure.database.models import ActivityLog
from app.infrastructure.database.session import get_session

router = APIRouter()


@router.get("", response_model=list[ActivityLogOut])
async def list_logs(
    limit: int = Query(default=200, ge=1, le=1000),
    session: AsyncSession = Depends(get_session),
) -> list[ActivityLogOut]:
    rows = (await session.execute(select(ActivityLog).order_by(desc(ActivityLog.created_at)).limit(limit))).scalars().all()
    return [
        ActivityLogOut(
            id=r.id,
            created_at=r.created_at,
            level=r.level,
            action=r.action,
            message=r.message,
            account_id=r.account_id,
            meta_json=r.meta_json,
        )
        for r in rows
    ]

