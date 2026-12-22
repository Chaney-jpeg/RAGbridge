from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "api_smoke.py"
SPEC = importlib.util.spec_from_file_location("ragbridge_api_smoke", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
smoke = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = smoke
SPEC.loader.exec_module(smoke)


class ApiSmokeHarnessTests(unittest.TestCase):
    def test_https_base_url_is_normalized(self) -> None:
        self.assertEqual(
            smoke.validate_base_url("https://api.example.test/v1/"),
            "https://api.example.test/v1",
        )

    def test_http_is_rejected(self) -> None:
        with self.assertRaises(smoke.SmokeTestError):
            smoke.validate_base_url("http://api.example.test")

    def test_credentials_in_base_url_are_rejected(self) -> None:
        with self.assertRaises(smoke.SmokeTestError):
            smoke.validate_base_url("https://user:secret@api.example.test")

    def test_query_and_fragment_are_rejected(self) -> None:
        with self.assertRaises(smoke.SmokeTestError):
            smoke.validate_base_url("https://api.example.test?token=secret")

    def test_multipart_contains_expected_field_and_payload(self) -> None:
        payload, content_type = smoke.make_multipart(
            "file", "fixture.pdf", "application/pdf", b"%PDF-test"
        )
        self.assertIn(b'name="file"; filename="fixture.pdf"', payload)
        self.assertIn(b"Content-Type: application/pdf", payload)
        self.assertIn(b"%PDF-test", payload)
        self.assertTrue(content_type.startswith("multipart/form-data; boundary="))

    def test_only_pdf_and_docx_are_supported(self) -> None:
        self.assertEqual(smoke.file_metadata(Path("manual.pdf")), ("application/pdf", ".pdf"))
        self.assertEqual(
            smoke.file_metadata(Path("manual.docx")),
            (smoke.DOCX_MIME, ".docx"),
        )
        with self.assertRaises(smoke.SmokeTestError):
            smoke.file_metadata(Path("manual.csv"))

    def test_multipart_filename_is_reduced_to_basename(self) -> None:
        payload, _ = smoke.make_multipart(
            "file", "../../private/fixture.pdf", "application/pdf", b"%PDF-test"
        )
        self.assertIn(b'filename="fixture.pdf"', payload)
        self.assertNotIn(b"private", payload)


if __name__ == "__main__":
    unittest.main()
