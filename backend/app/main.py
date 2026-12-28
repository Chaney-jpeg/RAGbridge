"""FastAPI application entry point."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.admin import router as admin_router
from app.api.routes.collections import router as collections_router
from app.api.routes.demo import router as demo_router
from app.api.routes.documents import router as documents_router
from app.api.routes.health import router as health_router
from app.api.routes.query import router as query_router
from app.core.config import settings
from app.core.database import close_database
from app.modules.ingestion.worker import run_worker


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Dispose of database connections when the application shuts down."""
    worker_task = (
        asyncio.create_task(run_worker(close_database_on_shutdown=False))
        if settings.run_ingestion_worker
        else None
    )
    try:
        yield
    finally:
        if worker_task is not None:
            worker_task.cancel()
            with suppress(asyncio.CancelledError):
                await worker_task
        await close_database()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
if origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )
app.include_router(health_router)
app.include_router(demo_router)
app.include_router(collections_router)
app.include_router(documents_router)
app.include_router(query_router)
app.include_router(admin_router)
