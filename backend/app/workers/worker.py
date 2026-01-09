from __future__ import annotations

from arq import cron
from arq.connections import RedisSettings

from app.core.config import settings
from app.workers.tasks import execute_daily_warmup, process_ai_replies


class WorkerSettings:
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    functions = [execute_daily_warmup, process_ai_replies]

    # Run the daily warmup once per day, and AI engagement every 5 minutes.
    cron_jobs = [
        cron(execute_daily_warmup, hour=2, minute=10),  # UTC, adjust per deployment
        cron(process_ai_replies, minute={0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55}),
    ]

