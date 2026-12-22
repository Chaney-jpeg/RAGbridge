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
LIST_LIMITS = {"tags": 10, "keywords": 10, "use_cases": 8}
MAX_ZIP_BYTES = 50 * 1024 * 1024
MAX_FILES = 1000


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
        required_scalars = {
            "name": r"(?m)^name:\s*[^\s#].*$",
            "description": r"(?m)^description:\s*\S",
            "summary": r"(?m)^summary:\s*\S",
            "version": r'(?m)^version:\s*["\']?\d+\.\d+\.\d+["\']?\s*$',
        }
        for field, pattern in required_scalars.items():
            if not re.search(pattern, frontmatter):
                errors.append(f"Frontmatter needs a valid {field} field.")

        summary = re.search(r"(?m)^summary:\s*(.+)$", frontmatter)
        if summary and len(summary.group(1).strip().strip('"\\'')) > 300:
            errors.append("Frontmatter summary exceeds Agensi's 300-character limit.")

        name = re.search(r"(?m)^name:\s*(.+)$", frontmatter)
        if name and len(name.group(1).strip().strip('"\\'')) > 60:
            errors.append("Frontmatter name exceeds Agensi's 60-character limit.")

        for field, limit in LIST_LIMITS.items():
            list_pattern = rf"(?ms)^{field}:\s*\n((?:[ \t]+-\s+\S.*\n?)+)"
            list_match = re.search(list_pattern, frontmatter)
            if not list_match:
                errors.append(f"Frontmatter needs a non-empty {field} list.")
            else:
                entries = re.findall(r"(?m)^\s+-\s+\S.*$", list_match.group(1))
                if len(entries) > limit:
                    errors.append(f"Frontmatter {field} exceeds Agensi's limit of {limit}.")

    for relative in DISTRIBUTABLE[1:]:
        if not (ROOT / relative).is_file():
            errors.append(f"Missing required reference: {relative}")

    root = ROOT.resolve()
    for relative in DISTRIBUTABLE:
        path = ROOT / relative
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
            if target.startswith(("https://", "http://", "#", "mailto:")):
                continue
            target_path = target.split("#", 1)[0].split("?", 1)[0]
            if not target_path:
                continue
            local = (path.parent / target_path).resolve()
            if root not in local.parents and local != root:
                errors.append(f"Relative link escapes package root in {relative}: {target}")
            elif not local.exists():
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
            archive.write(ROOT / relative, relative.as_posix())

    size = output.stat().st_size
    if size > MAX_ZIP_BYTES:
        output.unlink(missing_ok=True)
        print("ERROR: ZIP exceeds Agensi's 50 MB website-upload limit.")
        return 1

    with zipfile.ZipFile(output) as archive:
        names = archive.namelist()
        if (
            len(names) > MAX_FILES
            or len(names) != len(set(names))
            or names.count("SKILL.md") != 1
            or any(name.startswith(("/", "../")) for name in names)
            or any(name.startswith("ragbridge/") for name in names)
        ):
            output.unlink(missing_ok=True)
            print("ERROR: ZIP layout contains too many, duplicate, or invalid paths.")
            return 1
        if archive.testzip() is not None:
            output.unlink(missing_ok=True)
            print("ERROR: ZIP integrity check failed.")
            return 1

    print(f"Built {output}")
    print(f"Included {len(DISTRIBUTABLE)} files; {size} bytes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
