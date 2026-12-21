"""Safe operational query telemetry."""

import hashlib
import hmac
import logging
import uuid

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import QueryLog
from app.modules.auth.identity import AuthenticatedIdentity

logger = logging.getLogger(__name__)


async def record_query(
    session: AsyncSession,
    *,
    identity: AuthenticatedIdentity,
    request_id: uuid.UUID,
    question: str,
    collection_ids: list[uuid.UUID],
    retrieved_chunk_ids: list[uuid.UUID],
    latency_ms: int,
    model_id: str | None,
    outcome: str,
) -> None:
    """Persist identifiers and an optional HMAC only; never persist the raw question."""
    secret = settings.query_hash_secret
    question_hash = (
        hmac.new(secret.encode(), question.encode(), hashlib.sha256).hexdigest() if secret else None
    )
    session.add(
        QueryLog(
            application_id=identity.application_id,
            user_id=identity.user_id,
            request_id=request_id,
            question_hash=question_hash,
            collection_ids=[str(item) for item in collection_ids],
            retrieved_chunk_ids=[str(item) for item in retrieved_chunk_ids],
            latency_ms=max(latency_ms, 0),
            model_id=model_id,
            status=outcome,
        )
    )
    try:
        await session.commit()
    except SQLAlchemyError:
        await session.rollback()
        logger.warning(
            "Query telemetry could not be persisted",
            extra={
                "request_id": str(request_id),
                "application_id": str(identity.application_id),
            },
        )
