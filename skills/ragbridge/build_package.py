#!/usr/bin/env python3
"""Build a clean, portable ZIP containing the RAGBridge agent skill."""

from __future__ import annotations

import argparse
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "dist"
REQUIRED = ("SKILL.md", "README.md", "LISTING.md")
EXCLUDED_PARTS = {".git", "__pycache__", ".venv", "node_modules", "dist"}


def validate() -> list[str]:
    errors: list[str] = []
    for name in REQUIRED:
        if not (ROOT / name).is_file():
            errors.append(f"Missing required file: {name}")

    skill = ROOT / "SKILL.md"
    if skill.is_file():
        content = skill.read_text(encoding="utf-8")
        if not content.startswith("---\n"):
            errors.append("SKILL.md must begin with YAML frontmatter.")
        else:
            match = re.match(r"^---\n(.*?)\n---\n", content, re.DOTALL)
            if not match:
                errors.append("SKILL.md frontmatter is not closed.")
            else:
                frontmatter = match.group(1)
                if not re.search(r"(?m)^name:\s*\S+", frontmatter):
                    errors.append("SKILL.md frontmatter is missing name.")
                if not re.search(r"(?m)^description:\s*\S+", frontmatter):
                    errors.append("SKILL.md frontmatter is missing description.")

    for md in ROOT.rglob("*.md"):
        if any(part in EXCLUDED_PARTS for part in md.parts):
            continue
        text = md.read_text(encoding="utf-8")
        for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
            if target.startswith(("https://", "http://", "#", "mailto:")):
                continue
            local = (md.parent / target.split("#", 1)[0]).resolve()
            if not local.exists():
                errors.append(f"Broken relative link in {md.relative_to(ROOT)}: {target}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR / "ragbridge-knowledge-bridge-v0.1.0.zip")
    args = parser.parse_args()

    errors = validate()
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1

    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    files = [
        path for path in ROOT.rglob("*")
        if path.is_file()
        and not any(part in EXCLUDED_PARTS for part in path.parts)
        and path != output
        and path.suffix.lower() not in {".pyc"}
    ]

    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(files):
            archive.write(path, path.relative_to(ROOT))

    size = output.stat().st_size
    if size > 5 * 1024 * 1024:
        output.unlink(missing_ok=True)
        print("ERROR: ZIP exceeds 5 MB.")
        return 1

    print(f"Built {output}")
    print(f"Included {len(files)} files ({size} bytes).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
