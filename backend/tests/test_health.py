"""Tests for process health and database readiness endpoints."""

import asyncio
from collections.abc import AsyncIterator

import httpx
import pytest
import pytest_asyncio
from sqlalchemy.exc import SQLAlchemyError

from app import main as main_module
from app.api.routes import health as health_routes
from app.main import app


@pytest_asyncio.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client


@pytest.mark.asyncio
async def test_health_does_not_depend_on_database(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def database_must_not_be_checked() -> None:
        raise AssertionError("liveness must not check database readiness")

    monkeypatch.setattr(health_routes, "check_database", database_must_not_be_checked)

    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_readiness_returns_ready_when_database_is_available(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def database_is_ready() -> None:
        return None

    monkeypatch.setattr(health_routes, "check_database", database_is_ready)

    response = await client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


@pytest.mark.asyncio
async def test_readiness_returns_unavailable_when_database_fails(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def database_is_unavailable() -> None:
        raise SQLAlchemyError("database unavailable")

    monkeypatch.setattr(health_routes, "check_database", database_is_unavailable)

    response = await client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "not_ready", "dependency": "database"}


def test_render_hostname_is_normalized_to_https_origin() -> None:
    assert main_module.configured_cors_origins(
        "ragbridge-ui.onrender.com,https://localhost:3000"
    ) == [
        "https://ragbridge-ui.onrender.com",
        "https://localhost:3000",
    ]


@pytest.mark.asyncio
async def test_embedded_worker_starts_and_is_cancelled_with_api_lifespan(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    started = asyncio.Event()
    stopped = asyncio.Event()
    database_closed = asyncio.Event()

    async def fake_worker(*, close_database_on_shutdown: bool) -> None:
        assert close_database_on_shutdown is False
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            stopped.set()

    async def fake_close_database() -> None:
        database_closed.set()

    monkeypatch.setattr(main_module.settings, "run_ingestion_worker_in_api", True)
    monkeypatch.setattr(main_module, "run_worker", fake_worker)
    monkeypatch.setattr(main_module, "close_database", fake_close_database)

    async with main_module.lifespan(app):
        await asyncio.wait_for(started.wait(), timeout=1)

    assert stopped.is_set()
    assert database_closed.is_set()


@pytest.mark.asyncio
@pytest.mark.parametrize("enabled", [False, True])
async def test_demo_fixtures_are_seeded_only_when_enabled(
    enabled: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    seeded = False

    async def fake_seed_demo_fixtures() -> None:
        nonlocal seeded
        seeded = True

    async def fake_close_database() -> None:
        return None

    monkeypatch.setattr(main_module.settings, "demo_fixtures_enabled", enabled)
    monkeypatch.setattr(main_module.settings, "run_ingestion_worker_in_api", False)
    monkeypatch.setattr(main_module, "seed_demo_fixtures", fake_seed_demo_fixtures)
    monkeypatch.setattr(main_module, "close_database", fake_close_database)

    async with main_module.lifespan(app):
        pass

    assert seeded is enabled
