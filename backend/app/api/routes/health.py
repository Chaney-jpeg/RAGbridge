"""Liveness and readiness endpoints."""

from fastapi import APIRouter, Response
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import check_database

router = APIRouter()


@router.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    """Report that the API process is responsive."""
    return {"status": "ok"}


@router.get("/ready", tags=["health"])
async def readiness(response: Response) -> dict[str, str]:
    """Report whether required runtime dependencies are available."""
    try:
        await check_database()
    except SQLAlchemyError:
        response.status_code = 503
        return {"status": "not_ready", "dependency": "database"}

    return {"status": "ready"}
