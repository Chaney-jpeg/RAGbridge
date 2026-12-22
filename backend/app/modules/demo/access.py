"""Offline RS256 key and short-lived token helpers for the seeded demo identity."""

from __future__ import annotations

import base64
import binascii
import os
from datetime import UTC, datetime
from pathlib import Path

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app.core.config import REPOSITORY_ROOT
from app.modules.demo.fixtures import DEMO_APPLICATION_ID, DEMO_EXTERNAL_SUBJECT

DEFAULT_PRIVATE_KEY_PATH = Path.home() / ".config" / "ragbridge" / "demo-rs256-private.pem"
DEFAULT_TOKEN_LIFETIME_SECONDS = 900
MAX_TOKEN_LIFETIME_SECONDS = 3600


def _private_key_path(path: Path) -> Path:
    resolved = path.expanduser().resolve()
    try:
        resolved.relative_to(REPOSITORY_ROOT.resolve())
    except ValueError:
        return resolved
    raise ValueError("Store the demo signing key outside the repository.")


def generate_demo_private_key(path: Path = DEFAULT_PRIVATE_KEY_PATH) -> str:
    """Write a new private key outside the repository and return its public key as base64 PEM."""
    resolved_path = _private_key_path(path)
    resolved_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    try:
        descriptor = os.open(
            resolved_path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
    except FileExistsError as error:
        raise FileExistsError("Refusing to overwrite an existing demo signing key.") from error
    with os.fdopen(descriptor, "wb") as key_file:
        key_file.write(private_pem)

    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return base64.b64encode(public_pem).decode("ascii")


def create_demo_token(
    private_key_path: Path,
    *,
    issuer: str,
    audience: str,
    configured_public_key_b64: str,
    expires_in_seconds: int = DEFAULT_TOKEN_LIFETIME_SECONDS,
) -> str:
    """Sign the fixed demo identity only if its public key matches configured verifier input."""
    if not issuer.strip() or not audience.strip():
        raise ValueError("JWT issuer and audience must be configured.")
    if not 1 <= expires_in_seconds <= MAX_TOKEN_LIFETIME_SECONDS:
        raise ValueError("Demo token lifetime must be between 1 and 3600 seconds.")

    key_path = _private_key_path(private_key_path)
    try:
        loaded_key = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
    except (OSError, TypeError, ValueError) as error:
        raise ValueError("Could not load an unencrypted PEM demo signing key.") from error
    if not isinstance(loaded_key, rsa.RSAPrivateKey):
        raise ValueError("Demo signing key must be an RSA private key.")

    try:
        configured_public_pem = base64.b64decode(configured_public_key_b64, validate=True)
        configured_public_key = serialization.load_pem_public_key(configured_public_pem)
    except (binascii.Error, ValueError) as error:
        raise ValueError("Configured JWT public key must be base64-encoded PEM.") from error
    if not isinstance(configured_public_key, rsa.RSAPublicKey):
        raise ValueError("Configured JWT public key must be an RSA key.")
    if loaded_key.public_key().public_numbers() != configured_public_key.public_numbers():
        raise ValueError("Demo signing key does not match the configured JWT public key.")

    issued_at = int(datetime.now(UTC).timestamp())
    return jwt.encode(
        {
            "iss": issuer,
            "aud": audience,
            "exp": issued_at + expires_in_seconds,
            "iat": issued_at,
            "sub": DEMO_EXTERNAL_SUBJECT,
            "app_id": str(DEMO_APPLICATION_ID),
        },
        loaded_key,
        algorithm="RS256",
    )
