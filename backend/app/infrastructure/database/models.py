from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


class EmailAccount(Base, TimestampMixin):
    __tablename__ = "email_accounts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    smtp_host: Mapped[str] = mapped_column(String(255), nullable=False)
    smtp_port: Mapped[int] = mapped_column(Integer, default=587, nullable=False)
    smtp_username: Mapped[str] = mapped_column(String(255), nullable=False)
    smtp_password_enc: Mapped[str] = mapped_column(Text, nullable=False)  # encrypted via Fernet
    smtp_use_tls: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    imap_host: Mapped[str] = mapped_column(String(255), nullable=False)
    imap_port: Mapped[int] = mapped_column(Integer, default=993, nullable=False)
    imap_username: Mapped[str] = mapped_column(String(255), nullable=False)
    imap_password_enc: Mapped[str] = mapped_column(Text, nullable=False)  # encrypted via Fernet

    # Proxy per account (optional)
    proxy_type: Mapped[str | None] = mapped_column(String(20), nullable=True)  # socks5/http
    proxy_host: Mapped[str | None] = mapped_column(String(255), nullable=True)
    proxy_port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    proxy_username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    proxy_password_enc: Mapped[str | None] = mapped_column(Text, nullable=True)

    plans: Mapped[list["WarmupPlan"]] = relationship(back_populates="account", cascade="all,delete-orphan")


class SeedMailbox(Base, TimestampMixin):
    __tablename__ = "seed_mailboxes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class WarmupPlan(Base, TimestampMixin):
    __tablename__ = "warmup_plans"
    __table_args__ = (UniqueConstraint("account_id", name="uq_warmup_plans_account_id"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("email_accounts.id"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Daily volume targets (simple version)
    min_daily_volume: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    max_daily_volume: Mapped[int] = mapped_column(Integer, default=30, nullable=False)

    # CRITICAL: float, not Numeric/Decimal
    open_rate: Mapped[float] = mapped_column(Float, default=0.65, nullable=False)
    reply_rate: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    spam_rescue_rate: Mapped[float] = mapped_column(Float, default=0.15, nullable=False)

    recovery_mode_threshold: Mapped[float] = mapped_column(Float, default=0.4, nullable=False)
    score: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)  # 0..1 health score

    account: Mapped["EmailAccount"] = relationship(back_populates="plans")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    level: Mapped[str] = mapped_column(String(20), default="info", nullable=False)  # info/warn/error
    action: Mapped[str] = mapped_column(String(64), nullable=False)  # sent, opened, replied, moved_spam, bounce, etc.
    message: Mapped[str] = mapped_column(Text, nullable=False)

    account_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("email_accounts.id"), nullable=True)
    meta_json: Mapped[str | None] = mapped_column(Text, nullable=True)


class DeliveryEvent(Base):
    __tablename__ = "delivery_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    account_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    recipient_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # delivered/bounced/deferred
    response: Mapped[str | None] = mapped_column(Text, nullable=True)
    pmta_msg_id: Mapped[str | None] = mapped_column(String(128), nullable=True)

