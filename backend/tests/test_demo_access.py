"""Tests for offline demo key generation and RS256 token minting."""

import base64
import stat
from pathlib import Path

import jwt
import pytest

from app.core.config import REPOSITORY_ROOT, settings
from app.modules.auth.identity import verify_identity_token
from app.modules.demo.access import create_demo_token, generate_demo_private_key
from app.modules.demo.fixtures import DEMO_APPLICATION_ID, DEMO_EXTERNAL_SUBJECT

ISSUER = "https://ragbridge-demo.example"


def test_demo_token_matches_configured_rs256_verifier(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    private_key_path = tmp_path / "demo-private.pem"
    public_key_b64 = generate_demo_private_key(private_key_path)

    assert stat.S_IMODE(private_key_path.stat().st_mode) == 0o600
    monkeypatch.setattr(settings, "jwt_issuer", ISSUER)
    monkeypatch.setattr(settings, "jwt_audience", "ragbridge")
    monkeypatch.setattr(settings, "jwt_public_key_b64", public_key_b64)

    token = create_demo_token(
        private_key_path,
        issuer=ISSUER,
        audience="ragbridge",
        configured_public_key_b64=public_key_b64,
    )
    header = jwt.get_unverified_header(token)
    claims = jwt.decode(
        token,
        base64.b64decode(public_key_b64),
        algorithms=["RS256"],
        issuer=ISSUER,
        audience="ragbridge",
        options={"require": ["iss", "aud", "exp", "iat", "sub", "app_id"]},
    )
    identity = verify_identity_token(token)

    assert header["alg"] == "RS256"
    assert claims["sub"] == DEMO_EXTERNAL_SUBJECT
    assert claims["app_id"] == str(DEMO_APPLICATION_ID)
    assert claims["exp"] - claims["iat"] == 900
    assert identity.application_id == DEMO_APPLICATION_ID
    assert identity.external_subject_id == DEMO_EXTERNAL_SUBJECT


def test_demo_token_rejects_a_private_key_not_configured_for_verification(
    tmp_path: Path,
) -> None:
    private_key_path = tmp_path / "demo-private.pem"
    other_public_key_b64 = generate_demo_private_key(tmp_path / "other-private.pem")
    generate_demo_private_key(private_key_path)

    with pytest.raises(ValueError, match="does not match"):
        create_demo_token(
            private_key_path,
            issuer=ISSUER,
            audience="ragbridge",
            configured_public_key_b64=other_public_key_b64,
        )


def test_demo_key_generation_refuses_overwrite_and_repository_paths(
    tmp_path: Path,
) -> None:
    key_path = tmp_path / "demo-private.pem"
    generate_demo_private_key(key_path)
    with pytest.raises(FileExistsError, match="Refusing to overwrite"):
        generate_demo_private_key(key_path)

    with pytest.raises(ValueError, match="outside the repository"):
        generate_demo_private_key(REPOSITORY_ROOT / "demo-private.pem")
