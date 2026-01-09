from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.crypto import Crypto
from app.domain.models import EmailAccountCreate, EmailAccountOut, WarmupPlanCreate, WarmupPlanOut
from app.infrastructure.database.models import EmailAccount, WarmupPlan
from app.infrastructure.database.session import get_session

router = APIRouter()


@router.get("", response_model=list[EmailAccountOut])
async def list_accounts(session: AsyncSession = Depends(get_session)) -> list[EmailAccountOut]:
    rows = (await session.execute(select(EmailAccount).order_by(EmailAccount.created_at.desc()))).scalars().all()
    return [
        EmailAccountOut(
            id=r.id,
            email=r.email,
            display_name=r.display_name,
            is_active=r.is_active,
            smtp_host=r.smtp_host,
            smtp_port=r.smtp_port,
            smtp_username=r.smtp_username,
            smtp_use_tls=r.smtp_use_tls,
            imap_host=r.imap_host,
            imap_port=r.imap_port,
            imap_username=r.imap_username,
            proxy_type=r.proxy_type,
            proxy_host=r.proxy_host,
            proxy_port=r.proxy_port,
            proxy_username=r.proxy_username,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in rows
    ]


@router.post("", response_model=EmailAccountOut)
async def create_account(payload: EmailAccountCreate, session: AsyncSession = Depends(get_session)) -> EmailAccountOut:
    crypto = Crypto(settings.fernet_key)
    existing = await session.scalar(select(EmailAccount).where(EmailAccount.email == str(payload.email)))
    if existing:
        raise HTTPException(status_code=409, detail="Account already exists")

    proxy_password_enc = crypto.encrypt_str(payload.proxy_password) if payload.proxy_password else None

    row = EmailAccount(
        email=str(payload.email),
        display_name=payload.display_name,
        is_active=True,
        smtp_host=payload.smtp_host,
        smtp_port=payload.smtp_port,
        smtp_username=payload.smtp_username,
        smtp_password_enc=crypto.encrypt_str(payload.smtp_password),
        smtp_use_tls=payload.smtp_use_tls,
        imap_host=payload.imap_host,
        imap_port=payload.imap_port,
        imap_username=payload.imap_username,
        imap_password_enc=crypto.encrypt_str(payload.imap_password),
        proxy_type=payload.proxy_type,
        proxy_host=payload.proxy_host,
        proxy_port=payload.proxy_port,
        proxy_username=payload.proxy_username,
        proxy_password_enc=proxy_password_enc,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)

    return (await list_accounts(session=session))[0]


@router.post("/{account_id}/plan", response_model=WarmupPlanOut)
async def upsert_plan(
    account_id: uuid.UUID,
    payload: WarmupPlanCreate,
    session: AsyncSession = Depends(get_session),
) -> WarmupPlanOut:
    account = await session.get(EmailAccount, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    plan = await session.scalar(select(WarmupPlan).where(WarmupPlan.account_id == account_id))
    if not plan:
        plan = WarmupPlan(account_id=account_id)
        session.add(plan)

    plan.is_active = payload.is_active
    plan.min_daily_volume = payload.min_daily_volume
    plan.max_daily_volume = payload.max_daily_volume
    plan.open_rate = float(payload.open_rate)
    plan.reply_rate = float(payload.reply_rate)
    plan.spam_rescue_rate = float(payload.spam_rescue_rate)
    plan.recovery_mode_threshold = float(payload.recovery_mode_threshold)

    await session.commit()
    await session.refresh(plan)

    return WarmupPlanOut(
        id=plan.id,
        account_id=plan.account_id,
        is_active=plan.is_active,
        min_daily_volume=plan.min_daily_volume,
        max_daily_volume=plan.max_daily_volume,
        open_rate=float(plan.open_rate),
        reply_rate=float(plan.reply_rate),
        spam_rescue_rate=float(plan.spam_rescue_rate),
        recovery_mode_threshold=float(plan.recovery_mode_threshold),
        score=float(plan.score),
        created_at=plan.created_at,
        updated_at=plan.updated_at,
    )

