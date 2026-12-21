"""Tests for the optional ingestion worker in the API lifespan."""

import asyncio

import pytest

from app import main
from app.core.config import settings
from app.modules.ingestion import worker as worker_module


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


@pytest.mark.asyncio
async def test_worker_keeps_running_after_a_failed_cycle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = 0

    async def flaky_job(*args: object) -> bool:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise ConnectionError("database unavailable")
        raise asyncio.CancelledError

    monkeypatch.setattr(worker_module, "process_next_job", flaky_job)
    monkeypatch.setattr(worker_module, "get_document_storage", lambda: None)
    monkeypatch.setattr(worker_module, "get_embedding_provider", lambda: None)
    monkeypatch.setattr(worker_module, "ERROR_RETRY_SECONDS", 0)

    with pytest.raises(asyncio.CancelledError):
        await worker_module.run_worker(close_database_on_shutdown=False)

    assert calls == 2
