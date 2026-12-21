"""Create a local demo course, user and sign-in token. Local development only."""

import argparse
import asyncio
import base64
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import REPOSITORY_ROOT, settings
from app.core.database import close_database
from app.db.models import (
    Application,
    ApplicationAdministrator,
    Collection,
    CollectionMembership,
    MembershipRole,
    User,
)
from app.db.session import SessionFactory

APP_SLUG = "local-demo"
SUBJECT = "demo-user"
ENV_FILE = REPOSITORY_ROOT / ".env"
KEY_FILE = REPOSITORY_ROOT / ".local" / "demo_private_key.pem"
KEY_SETTING = "JWT_PUBLIC_KEY_B64"
PLACEHOLDER = "replace-with-base64-encoded-rs256-public-key"


def ensure_local(environment: str, database_url: str) -> None:
    """Refuse to create demo credentials anywhere but a developer's own machine."""
    if environment.lower() != "local" or make_url(database_url).host not in {
        "localhost",
        "127.0.0.1",
    }:
        raise SystemExit("Demo setup only runs with ENVIRONMENT=local and a localhost database.")


def load_or_create_key(path: Path) -> rsa.RSAPrivateKey:
    if path.exists():
        key = serialization.load_pem_private_key(path.read_bytes(), password=None)
        if not isinstance(key, rsa.RSAPrivateKey):
            raise SystemExit(f"{path} is not an RSA private key.")
        return key
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(mode=0o600)
    path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    return key


def set_public_key(env_file: Path, encoded: str, *, force: bool) -> bool:
    """Write the demo public key into .env; return True if the file changed."""
    if not env_file.exists():
        raise SystemExit("No .env file. Copy .env.example to .env first.")
    lines = env_file.read_text(encoding="utf-8").splitlines()
    current = ""
    for line in lines:
        if line.startswith(f"{KEY_SETTING}="):
            current = line.split("=", 1)[1].strip()
    if current == encoded:
        return False
    if current not in {"", PLACEHOLDER} and not force:
        raise SystemExit(
            f"{KEY_SETTING} already holds another key. Use --force only if it is not a real "
            "identity provider's key."
        )
    lines = [line for line in lines if not line.startswith(f"{KEY_SETTING}=")]
    lines.append(f"{KEY_SETTING}={encoded}")
    env_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return True


async def seed(session: AsyncSession) -> uuid.UUID:
    """Create the demo records once and return the demo application ID."""
    application = await session.scalar(select(Application).where(Application.slug == APP_SLUG))
    if application is not None:
        return application.id

    application = Application(name="Local demo", slug=APP_SLUG)
    session.add(application)
    await session.flush()
    user = User(application_id=application.id, external_subject_id=SUBJECT)
    collection = Collection(application_id=application.id, name="My first course")
    session.add_all([user, collection])
    await session.flush()
    session.add_all(
        [
            CollectionMembership(
                application_id=application.id,
                collection_id=collection.id,
                user_id=user.id,
                role=MembershipRole.MANAGER,
            ),
            ApplicationAdministrator(application_id=application.id, user_id=user.id),
        ]
    )
    await session.commit()
    return application.id


def make_token(key: rsa.RSAPrivateKey, application_id: uuid.UUID) -> str:
    if not settings.jwt_issuer:
        raise SystemExit("Set JWT_ISSUER in .env first.")
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
            "sub": SUBJECT,
            "app_id": str(application_id),
            "iat": now,
            "exp": now + timedelta(days=1),
        },
        key,
        algorithm="RS256",
    )


async def main(force: bool) -> None:
    ensure_local(settings.environment, settings.database_url)
    key = load_or_create_key(KEY_FILE)
    public_pem = key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    changed = set_public_key(ENV_FILE, base64.b64encode(public_pem).decode(), force=force)
    try:
        async with SessionFactory() as session:
            application_id = await seed(session)
    finally:
        await close_database()

    print("\nSign-in token (valid for 24 hours). Paste it into the web page:\n")
    print(make_token(key, application_id))
    if changed:
        print("\nThe key in .env changed: start (or restart) the API before signing in.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="replace an existing public key")
    asyncio.run(main(parser.parse_args().force))
