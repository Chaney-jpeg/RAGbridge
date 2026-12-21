"""Tests for process health and database readiness endpoints."""

from collections.abc import AsyncIterator

import httpx
import pytest
import pytest_asyncio
from sqlalchemy.exc import SQLAlchemyError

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
