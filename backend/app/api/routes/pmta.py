from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.infrastructure.database.models import DeliveryEvent
from app.infrastructure.database.session import get_session
from app.infrastructure.pmta.adapter import parse_webhook, verify_webhook

router = APIRouter()


@router.post("/webhook")
async def pmta_webhook(request: Request, session: AsyncSession = Depends(get_session)) -> dict:
    body = await request.body()
    if not settings.pmta_webhook_secret:
        raise HTTPException(status_code=400, detail="PMTA webhook not configured")

    sig = request.headers.get("X-MailFlow-Signature")
    if not verify_webhook(settings.pmta_webhook_secret, body, sig):
        raise HTTPException(status_code=401, detail="Invalid signature")

    payload = parse_webhook(body)
    # Expect shape: {status, account_email, recipient_email, response, pmta_msg_id}
    evt = DeliveryEvent(
        account_email=payload.get("account_email"),
        recipient_email=payload.get("recipient_email"),
        status=payload.get("status") or "unknown",
        response=payload.get("response"),
        pmta_msg_id=payload.get("pmta_msg_id"),
    )
    session.add(evt)
    await session.commit()
    return {"ok": True}

