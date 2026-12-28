"""JWT verification and resolution to a registered RAGBridge user."""

import base64
import binascii
import uuid
from dataclasses import dataclass
from typing import Any

import jwt
from jwt.exceptions import InvalidKeyError, InvalidTokenError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import Application, ApplicationStatus, User


class IdentityConfigurationError(Exception):
    """Raised when the trusted identity verifier is not configured correctly."""


class InvalidIdentityToken(Exception):
    """Raised when a bearer token does not meet the identity contract."""


@dataclass(frozen=True, slots=True)
class VerifiedIdentity:
    application_id: uuid.UUID
    external_subject_id: str


@dataclass(frozen=True, slots=True)
class AuthenticatedIdentity:
    application_id: uuid.UUID
    user_id: uuid.UUID
    external_subject_id: str


def verify_identity_token(token: str) -> VerifiedIdentity:
    """Verify a host or isolated-demo JWT using its issuer-specific RS256 key."""
    try:
        unverified_issuer = jwt.decode(
            token, options={"verify_signature": False, "verify_exp": False}
        ).get("iss")
    except InvalidTokenError as error:
        raise InvalidIdentityToken from error

    issuer: str | None
    encoded_key: str | None
    if unverified_issuer == settings.demo_jwt_issuer and settings.demo_jwt_public_key_b64:
        issuer = settings.demo_jwt_issuer
        encoded_key = settings.demo_jwt_public_key_b64
    else:
        issuer = settings.jwt_issuer
        encoded_key = settings.jwt_public_key_b64

    if not issuer or not encoded_key:
        raise IdentityConfigurationError("JWT issuer and public key must be configured")

    try:
        public_key = base64.b64decode(encoded_key, validate=True).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError) as error:
        raise IdentityConfigurationError("JWT public key must be base64-encoded PEM") from error

    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            issuer=issuer,
            audience=settings.jwt_audience,
            options={"require": ["iss", "aud", "exp", "iat", "sub", "app_id"]},
        )
    except InvalidKeyError as error:
        raise IdentityConfigurationError("JWT public key is not a valid RS256 key") from error
    except InvalidTokenError as error:
        raise InvalidIdentityToken from error

    subject = payload.get("sub")
    application_id_claim = payload.get("app_id")
    if not isinstance(subject, str) or not subject.strip():
        raise InvalidIdentityToken
    if not isinstance(application_id_claim, str):
        raise InvalidIdentityToken

    try:
        application_id = uuid.UUID(application_id_claim)
    except ValueError as error:
        raise InvalidIdentityToken from error

    return VerifiedIdentity(application_id=application_id, external_subject_id=subject)


async def resolve_identity(
    session: AsyncSession, verified: VerifiedIdentity
) -> AuthenticatedIdentity | None:
    """Map verified issuer subject and app claims to an active application/user pair."""
    active_application_id = await session.scalar(
        select(Application.id).where(
            Application.id == verified.application_id,
            Application.status == ApplicationStatus.ACTIVE,
        )
    )
    if active_application_id is None:
        return None

    user = await session.scalar(
        select(User).where(
            User.application_id == active_application_id,
            User.external_subject_id == verified.external_subject_id,
        )
    )
    if user is None:
        return None

    return AuthenticatedIdentity(
        application_id=active_application_id,
        user_id=user.id,
        external_subject_id=user.external_subject_id,
    )
