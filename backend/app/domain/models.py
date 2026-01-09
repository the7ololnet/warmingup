from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class EmailAccountCreate(BaseModel):
    email: EmailStr
    display_name: str | None = None

    smtp_host: str
    smtp_port: int = 587
    smtp_username: str
    smtp_password: str
    smtp_use_tls: bool = True

    imap_host: str
    imap_port: int = 993
    imap_username: str
    imap_password: str

    proxy_type: str | None = Field(default=None, description="socks5 or http")
    proxy_host: str | None = None
    proxy_port: int | None = None
    proxy_username: str | None = None
    proxy_password: str | None = None


class EmailAccountOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    display_name: str | None
    is_active: bool

    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_use_tls: bool

    imap_host: str
    imap_port: int
    imap_username: str

    proxy_type: str | None
    proxy_host: str | None
    proxy_port: int | None
    proxy_username: str | None

    created_at: datetime
    updated_at: datetime


class WarmupPlanCreate(BaseModel):
    is_active: bool = True
    min_daily_volume: int = 5
    max_daily_volume: int = 30

    # CRITICAL: float types only
    open_rate: float = 0.65
    reply_rate: float = 0.25
    spam_rescue_rate: float = 0.15

    recovery_mode_threshold: float = 0.4


class WarmupPlanOut(BaseModel):
    id: uuid.UUID
    account_id: uuid.UUID
    is_active: bool
    min_daily_volume: int
    max_daily_volume: int

    open_rate: float
    reply_rate: float
    spam_rescue_rate: float
    recovery_mode_threshold: float
    score: float

    created_at: datetime
    updated_at: datetime


class ActivityLogOut(BaseModel):
    id: uuid.UUID
    created_at: datetime
    level: str
    action: str
    message: str
    account_id: uuid.UUID | None
    meta_json: str | None


class SeedMailboxCreate(BaseModel):
    email: EmailStr
    is_active: bool = True


class SeedMailboxOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    is_active: bool
    created_at: datetime
    updated_at: datetime


class StatsOverviewOut(BaseModel):
    sent_24h: int
    inbox_rate_24h: float
    health_score: float
    active_accounts: int

