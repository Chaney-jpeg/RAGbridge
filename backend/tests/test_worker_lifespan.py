"""Tests for the optional ingestion worker in the API lifespan."""

import asyncio

import pytest

from app import main
from app.core.config import settings


@pytest.mark.asyncio
async def test_embedded_worker_starts_and_stops_with_api_lifespan(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    started = asyncio.Event()
    stopped = asyncio.Event()

    async def worker(*, close_database_on_shutdown: bool) -> None:
        assert close_database_on_shutdown is False
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            stopped.set()

    async def close_database() -> None:
        return None

    monkeypatch.setattr(settings, "run_ingestion_worker", True)
    monkeypatch.setattr(main, "run_worker", worker)
    monkeypatch.setattr(main, "close_database", close_database)

    async with main.app.router.lifespan_context(main.app):
        await started.wait()

    await stopped.wait()
