"""FastAPI application entry point."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.admin import router as admin_router
from app.api.routes.collections import router as collections_router
from app.api.routes.documents import router as documents_router
from app.api.routes.health import router as health_router
from app.api.routes.query import router as query_router
from app.core.config import settings
from app.core.database import close_database
from app.modules.demo.fixtures import seed_demo_fixtures
from app.modules.ingestion.worker import run_worker


def configured_cors_origins(value: str) -> list[str]:
    """Normalize Render's hostname-only service reference into browser origins."""
    origins = [origin.strip() for origin in value.split(",") if origin.strip()]
    return [
        origin if origin.startswith(("http://", "https://")) else f"https://{origin}"
        for origin in origins
    ]


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Run the optional co-hosted free-tier worker and dispose shared connections."""
    try:
        if settings.demo_fixtures_enabled:
            await seed_demo_fixtures()
        if settings.run_ingestion_worker_in_api:
            async with asyncio.TaskGroup() as task_group:
                worker_task = task_group.create_task(
                    run_worker(close_database_on_shutdown=False),
                    name="ragbridge-ingestion-worker",
                )
                try:
                    yield
                finally:
                    worker_task.cancel()
        else:
            yield
    finally:
        await close_database()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
origins = configured_cors_origins(settings.cors_origins)
if origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )
app.include_router(health_router)
app.include_router(collections_router)
app.include_router(documents_router)
app.include_router(query_router)
app.include_router(admin_router)
