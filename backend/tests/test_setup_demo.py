"""Safety checks for the local demo setup script."""

from pathlib import Path

import pytest

from scripts.setup_demo import PLACEHOLDER, ensure_local, set_public_key


@pytest.mark.parametrize(
    ("environment", "url"),
    [
        ("production", "postgresql+asyncpg://u:p@localhost/db"),
        ("local", "postgresql+asyncpg://u:p@db.example.com/db"),
    ],
)
def test_demo_setup_refuses_non_local_targets(environment: str, url: str) -> None:
    with pytest.raises(SystemExit):
        ensure_local(environment, url)


def test_demo_setup_does_not_overwrite_a_real_key(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(f"A=1\nJWT_PUBLIC_KEY_B64={PLACEHOLDER}\n")

    assert set_public_key(env_file, "first", force=False) is True
    assert set_public_key(env_file, "first", force=False) is False
    with pytest.raises(SystemExit):
        set_public_key(env_file, "second", force=False)
    assert env_file.read_text() == "A=1\nJWT_PUBLIC_KEY_B64=first\n"
