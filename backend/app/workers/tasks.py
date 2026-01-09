from __future__ import annotations

import json
import random
from datetime import datetime

from openai import AsyncOpenAI
from sqlalchemy import select

from app.core.config import settings
from app.core.crypto import Crypto
from app.infrastructure.database.models import ActivityLog, EmailAccount, SeedMailbox, WarmupPlan
from app.infrastructure.database.session import async_session_factory
from app.infrastructure.imap.manager import IMAPManager, ProxyConfig
from app.infrastructure.smtp.adapter import SMTPAdapter, SMTPConfig
from app.services.warmup_service import compute_daily_target


def _log(session, *, level: str, action: str, message: str, account_id=None, meta: dict | None = None) -> None:
    session.add(
        ActivityLog(
            level=level,
            action=action,
            message=message,
            account_id=account_id,
            meta_json=json.dumps(meta) if meta else None,
        )
    )


async def execute_daily_warmup(ctx: dict) -> dict:
    """
    Fetch active warmup plans, compute today's target volume, and send warmup emails
    via SMTPAdapter to active seed mailboxes.
    """
    crypto = Crypto(settings.fernet_key)

    async with async_session_factory() as session:
        plans = (
            await session.execute(
                select(WarmupPlan, EmailAccount)
                .join(EmailAccount, EmailAccount.id == WarmupPlan.account_id)
                .where(WarmupPlan.is_active.is_(True), EmailAccount.is_active.is_(True))
            )
        ).all()

        seeds = (await session.execute(select(SeedMailbox).where(SeedMailbox.is_active.is_(True)))).scalars().all()
        seed_emails = [s.email for s in seeds]
        if not seed_emails:
            _log(session, level="warn", action="warmup_skip", message="No active seed mailboxes configured")
            await session.commit()
            return {"ok": True, "sent": 0}

        total_sent = 0
        for plan, account in plans:
            try:
                target = compute_daily_target(plan.min_daily_volume, plan.max_daily_volume)
                if target <= 0:
                    continue

                smtp = SMTPAdapter(
                    SMTPConfig(
                        host=account.smtp_host,
                        port=account.smtp_port,
                        username=account.smtp_username,
                        password=crypto.decrypt_str(account.smtp_password_enc),
                        use_tls=account.smtp_use_tls,
                    )
                )

                for i in range(target):
                    to_email = random.choice(seed_emails)
                    subject = f"Quick question ({datetime.utcnow().strftime('%b %d')})"
                    body = (
                        "Hey there,\n\n"
                        "Hope your week is going well. Quick question—did you have any availability next week?\n\n"
                        "Thanks!\n"
                    )
                    smtp.send(from_email=account.email, to_email=to_email, subject=subject, text_body=body)
                    total_sent += 1
                    _log(
                        session,
                        level="info",
                        action="sent",
                        message=f"Sent warmup email to {to_email}",
                        account_id=account.id,
                        meta={"to": to_email, "subject": subject, "plan_id": str(plan.id), "i": i + 1, "target": target},
                    )
            except Exception as e:
                _log(
                    session,
                    level="error",
                    action="send_error",
                    message=f"Warmup send failed: {type(e).__name__}: {e}",
                    account_id=account.id,
                )

        await session.commit()
        return {"ok": True, "sent": total_sent}


async def process_ai_replies(ctx: dict) -> dict:
    """
    For each active account, connect via IMAP, rescue spam, fetch unseen messages,
    generate human-like replies using OpenAI, and send replies via SMTPAdapter.
    """
    if not settings.openai_api_key:
        return {"ok": True, "skipped": True, "reason": "OPENAI_API_KEY not set"}

    crypto = Crypto(settings.fernet_key)
    client = AsyncOpenAI(api_key=settings.openai_api_key)

    replied = 0
    rescued = 0

    async with async_session_factory() as session:
        accounts = (await session.execute(select(EmailAccount).where(EmailAccount.is_active.is_(True)))).scalars().all()
        for account in accounts:
            try:
                proxy = None
                if account.proxy_type and account.proxy_host and account.proxy_port:
                    proxy = ProxyConfig(
                        proxy_type=account.proxy_type,
                        host=account.proxy_host,
                        port=int(account.proxy_port),
                        username=account.proxy_username,
                        password=crypto.decrypt_str(account.proxy_password_enc) if account.proxy_password_enc else None,
                    )

                imap = IMAPManager(
                    host=account.imap_host,
                    port=account.imap_port,
                    username=account.imap_username,
                    password=crypto.decrypt_str(account.imap_password_enc),
                    proxy=proxy,
                )

                moved = imap.move_spam_to_inbox_mark_safe()
                if moved:
                    rescued += moved
                    _log(
                        session,
                        level="info",
                        action="moved_spam",
                        message=f"Moved {moved} spam messages to inbox and marked safe",
                        account_id=account.id,
                        meta={"moved": moved},
                    )

                msgs = imap.fetch_unseen_messages(limit=10)
                if not msgs:
                    continue

                smtp = SMTPAdapter(
                    SMTPConfig(
                        host=account.smtp_host,
                        port=account.smtp_port,
                        username=account.smtp_username,
                        password=crypto.decrypt_str(account.smtp_password_enc),
                        use_tls=account.smtp_use_tls,
                    )
                )

                for m in msgs:
                    from_email = m["from_email"]
                    if not from_email:
                        continue

                    prompt = (
                        "You are replying to an email as a real human. Keep it short, friendly, and natural. "
                        "Do not mention you are an AI. If the sender asked for scheduling, suggest a couple times. "
                        "Sign with a first name.\n\n"
                        f"Subject: {m['subject']}\n"
                        f"Email:\n{m['body_text']}\n"
                    )

                    completion = await client.chat.completions.create(
                        model=settings.openai_model,
                        messages=[
                            {"role": "system", "content": "You write concise, natural email replies."},
                            {"role": "user", "content": prompt},
                        ],
                        temperature=0.7,
                        max_tokens=220,
                    )
                    reply_text = (completion.choices[0].message.content or "").strip()
                    if not reply_text:
                        continue

                    # TODO in prompt: Send reply via SMTP -> implemented below
                    smtp.send(
                        from_email=account.email,
                        to_email=from_email,
                        subject=f"Re: {m['subject']}".strip(),
                        text_body=reply_text,
                        in_reply_to=m.get("message_id"),
                        references=m.get("references"),
                    )
                    replied += 1
                    _log(
                        session,
                        level="info",
                        action="replied",
                        message=f"Sent AI reply to {from_email}",
                        account_id=account.id,
                        meta={"to": from_email, "subject": m["subject"]},
                    )
            except Exception as e:
                _log(
                    session,
                    level="error",
                    action="ai_reply_error",
                    message=f"AI reply failed: {type(e).__name__}: {e}",
                    account_id=account.id,
                )

        await session.commit()
        return {"ok": True, "replied": replied, "rescued": rescued}

