"""Generate the demo signing key locally or mint a short-lived demo bearer token."""

from __future__ import annotations

import argparse
from pathlib import Path

from app.modules.demo.access import (
    DEFAULT_PRIVATE_KEY_PATH,
    DEFAULT_TOKEN_LIFETIME_SECONDS,
    MAX_TOKEN_LIFETIME_SECONDS,
    create_demo_token,
    generate_demo_private_key,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    keygen = commands.add_parser("keygen", help="Create a local RS256 key outside the repository.")
    keygen.add_argument("--private-key", type=Path, default=DEFAULT_PRIVATE_KEY_PATH)

    token = commands.add_parser("token", help="Mint a short-lived token for the seeded viewer.")
    token.add_argument("--private-key", type=Path, default=DEFAULT_PRIVATE_KEY_PATH)
    token.add_argument(
        "--expires-in",
        type=int,
        default=DEFAULT_TOKEN_LIFETIME_SECONDS,
        metavar="SECONDS",
        help=f"Token lifetime (1-{MAX_TOKEN_LIFETIME_SECONDS}, default 900).",
    )

    args = parser.parse_args()
    if args.command == "keygen":
        try:
            public_key_b64 = generate_demo_private_key(args.private_key)
        except (FileExistsError, OSError, ValueError) as error:
            parser.error(str(error))
        print(f"Private key saved outside the repository: {args.private_key.expanduser()}")
        print("Set this value as JWT_PUBLIC_KEY_B64 in the Render API environment:")
        print(public_key_b64)
        return

    from app.core.config import settings

    if not settings.jwt_issuer or not settings.jwt_public_key_b64:
        parser.error("Set JWT_ISSUER and JWT_PUBLIC_KEY_B64 in the local untracked .env first.")
    try:
        bearer_token = create_demo_token(
            args.private_key,
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
            configured_public_key_b64=settings.jwt_public_key_b64,
            expires_in_seconds=args.expires_in,
        )
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(bearer_token)


if __name__ == "__main__":
    main()
