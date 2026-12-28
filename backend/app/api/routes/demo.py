"""Short-lived, isolated public demo identity provisioning."""

import base64
import binascii
import time
import uuid
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel

from app.api.dependencies import DatabaseSession
from app.core.config import settings
from app.db.models import (
    Application,
    Collection,
    CollectionMembership,
    MembershipRole,
    User,
)

router = APIRouter(prefix="/api/v1/demo", tags=["public demo"])
_rate_windows: dict[str, deque[float]] = defaultdict(deque)
_RATE_LIMIT = 5
_RATE_WINDOW_SECONDS = 3600


class DemoSessionResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    collection_id: uuid.UUID


def _allow_demo_request(client_key: str) -> bool:
    """Best-effort per-process throttle; production should add a shared rate limiter."""
    now = time.monotonic()
    window = _rate_windows[client_key]
    while window and window[0] <= now - _RATE_WINDOW_SECONDS:
        window.popleft()
    if len(window) >= _RATE_LIMIT:
        return False
    window.append(now)
    return True


@router.post("/session", response_model=DemoSessionResponse, status_code=status.HTTP_201_CREATED)
async def create_demo_session(
    request: Request,
    session: DatabaseSession,
) -> DemoSessionResponse:
    """Create a new tenant, user, and collection for one short-lived visitor session."""
    if not settings.demo_enabled:
        raise HTTPException(status_code=404, detail="Public demo is not enabled.")

    client_key = request.client.host if request.client else "unknown"
    if not _allow_demo_request(client_key):
        raise HTTPException(status_code=429, detail="Demo session limit reached. Try again later.")

    try:
        private_key = base64.b64decode(
            settings.demo_jwt_private_key_b64 or "", validate=True
        ).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError) as error:
        raise HTTPException(status_code=503, detail="Demo identity is not configured.") from error

    now = datetime.now(UTC)
    application_id = uuid.uuid4()
    user_id = uuid.uuid4()
    collection_id = uuid.uuid4()
    session_id = uuid.uuid4()
    application = Application(
        id=application_id,
        name="RAGBridge public demo",
        slug=f"public-demo-{application_id.hex}",
    )
    user = User(
        id=user_id,
        application_id=application_id,
        external_subject_id=f"visitor-{session_id}",
        display_name="Demo visitor",
    )
    collection = Collection(
        id=collection_id,
        application_id=application_id,
        name="Sample course materials",
        description="An isolated collection for this temporary demo session.",
        external_reference="public-demo",
    )
    membership = CollectionMembership(
        application_id=application_id,
        collection_id=collection_id,
        user_id=user_id,
        role=MembershipRole.MANAGER,
    )
    # Flush each parent row before inserting rows that reference its composite
    # application-scoped key. The ORM has no relationships to infer this order.
    session.add(application)
    await session.flush()
    session.add(user)
    await session.flush()
    session.add(collection)
    await session.flush()
    session.add(membership)
    await session.commit()

    expires_at = now + timedelta(seconds=settings.demo_token_ttl_seconds)
    token = jwt.encode(
        {
            "iss": settings.demo_jwt_issuer,
            "aud": settings.jwt_audience,
            "sub": user.external_subject_id,
            "app_id": str(application_id),
            "iat": int(now.timestamp()),
            "exp": int(expires_at.timestamp()),
        },
        private_key,
        algorithm="RS256",
    )
    return DemoSessionResponse(
        access_token=token,
        expires_in=settings.demo_token_ttl_seconds,
        collection_id=collection_id,
    )
