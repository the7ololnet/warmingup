from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import accounts, logs, pmta, seeds, stats, warmup

router = APIRouter()

router.include_router(stats.router, prefix="/stats", tags=["stats"])
router.include_router(logs.router, prefix="/logs", tags=["logs"])
router.include_router(accounts.router, prefix="/accounts", tags=["accounts"])
router.include_router(seeds.router, prefix="/seeds", tags=["seeds"])
router.include_router(warmup.router, prefix="/warmup", tags=["warmup"])
router.include_router(pmta.router, prefix="/pmta", tags=["pmta"])

