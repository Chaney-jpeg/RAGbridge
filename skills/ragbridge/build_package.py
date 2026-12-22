#!/usr/bin/env python3
"""Validate and build the Agensi upload ZIP for this skill."""

from __future__ import annotations

import argparse
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_OUTPUT = ROOT / "dist" / "ragbridge-knowledge-bridge-v0.1.0.zip"
# Explicit allowlist: developer tooling and prompts must never ship to buyers.
DISTRIBUTABLE = [
    Path("SKILL.md"),
    Path("references/api-contract.md"),
    Path("references/behavior-tests.md"),
    Path("references/validation-checklist.md"),
]


def validate() -> list[str]:
    errors: list[str] = []
    skill_path = ROOT / "SKILL.md"
    if not skill_path.is_file():
        return ["Missing required SKILL.md at package root."]

    content = skill_path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", content, re.DOTALL)
    if not match:
        errors.append("SKILL.md must start with valid YAML frontmatter.")
    else:
        frontmatter = match.group(1)
        if not re.search(r"(?m)^name:\s*[a-z0-9][a-z0-9-]*\s*$", frontmatter):
            errors.append("Frontmatter needs a lowercase hyphenated name.")
        if not re.search(r"(?m)^description:\s*\S", frontmatter):
            errors.append("Frontmatter needs a non-empty description.")

    for relative in DISTRIBUTABLE[1:]:
        if not (ROOT / relative).is_file():
            errors.append(f"Missing required reference: {relative}")

    for relative in DISTRIBUTABLE:
        path = ROOT / relative
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
            if target.startswith(("https://", "http://", "#", "mailto:")):
                continue
            local = (path.parent / target.split("#", 1)[0]).resolve()
            if not local.exists():
                errors.append(f"Broken relative link in {relative}: {target}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    errors = validate()
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1

    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for relative in DISTRIBUTABLE:
            # Archive entries are rooted directly at SKILL.md, not nested in a
            # repository folder; this matches a single-skill ZIP package.
            archive.write(ROOT / relative, relative.as_posix())

    size = output.stat().st_size
    if size > 5 * 1024 * 1024:
        output.unlink(missing_ok=True)
        print("ERROR: ZIP exceeds 5 MiB.")
        return 1

    with zipfile.ZipFile(output) as archive:
        names = archive.namelist()
        if "SKILL.md" not in names or any(name.startswith("ragbridge/") for name in names):
            output.unlink(missing_ok=True)
            print("ERROR: ZIP layout is not rooted at SKILL.md.")
            return 1

    print(f"Built {output}")
    print(f"Included {len(DISTRIBUTABLE)} files; {size} bytes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
