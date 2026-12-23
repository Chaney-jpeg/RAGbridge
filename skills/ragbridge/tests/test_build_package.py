from __future__ import annotations

import importlib.util
import io
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).resolve().parents[1] / "build_package.py"
SPEC = importlib.util.spec_from_file_location("ragbridge_build_package", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


class PackageBuilderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        (self.root / "references").mkdir()
        (self.root / "SKILL.md").write_text(
            "---\nname: ragbridge-test\ndescription: Use when testing this skill.\n---\n\n# Test\n",
            encoding="utf-8",
        )
        (self.root / "README.md").write_text("# Readme\n", encoding="utf-8")
        (self.root / "references" / "rag-architecture-patterns.md").write_text(
            "# Architecture patterns\n", encoding="utf-8"
        )
        (self.root / "references" / "integration-playbook.md").write_text(
            "# Integration playbook\n", encoding="utf-8"
        )
        (self.root / "references" / "integration-plan-template.md").write_text(
            "# Integration plan\n", encoding="utf-8"
        )
        self.distributable = [
            Path("SKILL.md"),
            Path("README.md"),
            Path("references/rag-architecture-patterns.md"),
            Path("references/integration-playbook.md"),
            Path("references/integration-plan-template.md"),
        ]
        self.root_patch = patch.object(builder, "ROOT", self.root)
        self.files_patch = patch.object(builder, "DISTRIBUTABLE", self.distributable)
        self.root_patch.start()
        self.files_patch.start()

    def tearDown(self) -> None:
        self.files_patch.stop()
        self.root_patch.stop()
        self.temp_dir.cleanup()

    def test_valid_package_passes_validation(self) -> None:
        self.assertEqual(builder.validate(), [])

    def test_invalid_frontmatter_is_rejected(self) -> None:
        (self.root / "SKILL.md").write_text("# Missing frontmatter\n", encoding="utf-8")
        self.assertTrue(any("frontmatter" in error.lower() for error in builder.validate()))

    def test_missing_reference_is_reported(self) -> None:
        (self.root / "references" / "rag-architecture-patterns.md").unlink()
        self.assertTrue(any("rag-architecture-patterns.md" in error for error in builder.validate()))

    def test_broken_relative_link_is_reported(self) -> None:
        (self.root / "SKILL.md").write_text(
            "---\nname: ragbridge-test\ndescription: Use when testing this skill.\n---\n\n[missing](references/nope.md)\n",
            encoding="utf-8",
        )
        self.assertTrue(any("Broken relative link" in error for error in builder.validate()))

    def test_link_escape_is_rejected(self) -> None:
        (self.root / "SKILL.md").write_text(
            "---\nname: ragbridge-test\ndescription: Use when testing this skill.\n---\n\n[escape](../../outside.md)\n",
            encoding="utf-8",
        )
        self.assertTrue(any("escapes skill folder" in error for error in builder.validate()))

    def test_symlink_is_rejected(self) -> None:
        target = self.root / "outside.md"
        target.write_text("not package content", encoding="utf-8")
        (self.root / "README.md").unlink()
        (self.root / "README.md").symlink_to(target)
        self.assertTrue(any("Symlinks are not allowed" in error for error in builder.validate()))

    def test_build_creates_single_top_level_skill_folder(self) -> None:
        output = self.root / "dist" / "skill.zip"
        (self.root / "COPILOT_FINAL_PROMPT.md").write_text("do not ship", encoding="utf-8")
        with patch.object(sys, "argv", ["build_package.py", "--output", str(output)]):
            with redirect_stdout(io.StringIO()):
                exit_code = builder.main()
        self.assertEqual(exit_code, 0)
        expected = [(Path(builder.SKILL_FOLDER) / path).as_posix() for path in self.distributable]
        with zipfile.ZipFile(output) as archive:
            self.assertEqual(archive.namelist(), expected)
            self.assertIsNone(archive.testzip())
            self.assertNotIn("COPILOT_FINAL_PROMPT.md", archive.namelist())


if __name__ == "__main__":
    unittest.main()
