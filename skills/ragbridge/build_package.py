#!/usr/bin/env python3
"""Validate and build the Agensi upload ZIP for RAGBridge RAG Integration Engineer."""

from __future__ import annotations

import argparse
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILL_FOLDER = "ragbridge-rag-integration"
DEFAULT_OUTPUT = ROOT / "dist" / "ragbridge-rag-integration-v0.3.0.zip"
DISTRIBUTABLE = [
    Path("SKILL.md"),
    Path("README.md"),
    Path("references/rag-architecture-patterns.md"),
    Path("references/integration-playbook.md"),
    Path("references/integration-plan-template.md"),
]
MAX_ZIP_BYTES = 50 * 1024 * 1024
MAX_FILES = 1000


def validate() -> list[str]:
    errors: list[str] = []
    skill_path = ROOT / "SKILL.md"
    if not skill_path.is_file() or skill_path.is_symlink():
        return ["Missing required regular SKILL.md at skill root."]

    content = skill_path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", content, re.DOTALL)
    if not match:
        errors.append("SKILL.md must start with valid YAML frontmatter.")
    else:
        frontmatter = match.group(1)
        if not re.search(r"(?m)^name:\s*[a-z0-9][a-z0-9-]*\s*$", frontmatter):
            errors.append("Frontmatter needs a lowercase hyphenated name.")
        description = re.search(r"(?m)^description:\s*(.+)$", frontmatter)
        if not description:
            errors.append("Frontmatter needs a non-empty description.")
        elif len(description.group(1)) > 1024:
            errors.append("Frontmatter description exceeds 1024 characters.")

    for relative in DISTRIBUTABLE:
        path = ROOT / relative
        if path.is_symlink():
            errors.append(f"Symlinks are not allowed in the package: {relative}")
        elif not path.is_file():
            errors.append(f"Missing required distributable file: {relative}")

    root = ROOT.resolve()
    for relative in DISTRIBUTABLE:
        path = ROOT / relative
        if not path.is_file() or path.is_symlink():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"Distributable files must be UTF-8 text: {relative}")
            continue
        for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
            if target.startswith(("https://", "http://", "#", "mailto:")):
                continue
            target_path = target.split("#", 1)[0].split("?", 1)[0]
            if not target_path:
                continue
            local = (path.parent / target_path).resolve()
            if root not in local.parents and local != root:
                errors.append(f"Relative link escapes skill folder in {relative}: {target}")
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
            archive.write(ROOT / relative, (Path(SKILL_FOLDER) / relative).as_posix())

    size = output.stat().st_size
    if size > MAX_ZIP_BYTES:
        output.unlink(missing_ok=True)
        print("ERROR: ZIP exceeds Agensi's 50 MB website-upload limit.")
        return 1

    with zipfile.ZipFile(output) as archive:
        names = archive.namelist()
        expected = {(Path(SKILL_FOLDER) / path).as_posix() for path in DISTRIBUTABLE}
        top_levels = {name.split("/", 1)[0] for name in names}
        if (
            len(names) > MAX_FILES
            or len(names) != len(set(names))
            or set(names) != expected
            or top_levels != {SKILL_FOLDER}
            or f"{SKILL_FOLDER}/SKILL.md" not in names
        ):
            output.unlink(missing_ok=True)
            print("ERROR: ZIP does not contain exactly one clean skill folder.")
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
