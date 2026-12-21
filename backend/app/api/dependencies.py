"""Shared request dependencies for database and verified caller identity."""

from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.modules.auth.identity import (
    AuthenticatedIdentity,
    IdentityConfigurationError,
    InvalidIdentityToken,
    resolve_identity,
    verify_identity_token,
)

bearer_scheme = HTTPBearer(auto_error=False)
DatabaseSession = Annotated[AsyncSession, Depends(get_session)]


async def get_current_identity(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    session: DatabaseSession,
) -> AuthenticatedIdentity:
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Bearer token required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        verified = verify_identity_token(credentials.credentials)
    except IdentityConfigurationError as error:
        raise HTTPException(
            status_code=503, detail="Identity verification is not configured."
        ) from error
    except InvalidIdentityToken as error:
        raise HTTPException(
            status_code=401,
            detail="Invalid bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error

    identity = await resolve_identity(session, verified)
    if identity is None:
        raise HTTPException(
            status_code=403, detail="Identity is not registered for an active application."
        )
    return identity


CurrentIdentity = Annotated[AuthenticatedIdentity, Depends(get_current_identity)]
