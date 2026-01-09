from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import router as api_router
from app.core.config import settings
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import engine


def create_app() -> FastAPI:
    app = FastAPI(title="MailFlow AI API")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    async def health() -> dict:
        return {"ok": True}

    @app.on_event("startup")
    async def on_startup() -> None:
        # For production, prefer Alembic migrations. Kept simple for Compose.
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    app.include_router(api_router, prefix=settings.api_prefix)
    return app


app = create_app()

