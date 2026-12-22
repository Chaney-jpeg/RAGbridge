#!/usr/bin/env python3
"""Opt-in, non-destructive-by-default RAGBridge API smoke test.

The token is read only from RAGBRIDGE_TOKEN. It is never printed or included in a URL.
Uploads and model-backed queries require explicit flags.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

DEFAULT_TIMEOUT = 15
DEFAULT_MAX_UPLOAD_BYTES = 10 * 1024 * 1024
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class SmokeTestError(Exception):
    """Safe, user-facing smoke-test error."""


@dataclass
class ApiResponse:
    status: int
    payload: Any


class NoRedirectHandler(HTTPRedirectHandler):
    """Never forward an Authorization header to a redirected host."""

    def redirect_request(self, req: Request, fp: Any, code: int, msg: str, headers: Any, newurl: str):
        return None


def validate_base_url(value: str) -> str:
    parsed = urlsplit(value.strip())
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        raise SmokeTestError("RAGBridge base URL must be an HTTPS URL with a hostname.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise SmokeTestError("Base URL must not contain credentials, a query string, or a fragment.")
    try:
        port = parsed.port
    except ValueError as error:
        raise SmokeTestError("Base URL contains an invalid port.") from error
    if port is not None and not (1 <= port <= 65535):
        raise SmokeTestError("Base URL contains an invalid port.")
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path.rstrip("/"), "", ""))


def parse_json(raw: bytes) -> Any:
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


class ApiClient:
    def __init__(self, base_url: str, token: str | None, timeout: int = DEFAULT_TIMEOUT):
        self.base_url = validate_base_url(base_url)
        self.token = token
        self.timeout = timeout
        self.opener = build_opener(NoRedirectHandler())

    def request(
        self,
        path: str,
        *,
        method: str = "GET",
        body: bytes | None = None,
        content_type: str | None = None,
        authenticated: bool = True,
    ) -> ApiResponse:
        headers = {"Accept": "application/json"}
        if content_type:
            headers["Content-Type"] = content_type
        if authenticated and self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        request = Request(
            f"{self.base_url}{path}",
            data=body,
            headers=headers,
            method=method,
        )
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                return ApiResponse(response.status, parse_json(response.read()))
        except HTTPError as error:
            return ApiResponse(error.code, parse_json(error.read()))
        except (URLError, TimeoutError, OSError) as error:
            # Do not include the exception string: it may contain request details.
            raise SmokeTestError(f"Network request failed ({type(error).__name__}).") from None


def make_multipart(field_name: str, filename: str, mime_type: str, payload: bytes) -> tuple[bytes, str]:
    boundary = f"ragbridge-{uuid.uuid4().hex}"
    safe_filename = Path(filename).name.replace('"', "")
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{field_name}"; filename="{safe_filename}"\r\n'
        f"Content-Type: {mime_type}\r\n\r\n"
    ).encode("utf-8") + payload + f"\r\n--{boundary}--\r\n".encode("ascii")
    return body, f"multipart/form-data; boundary={boundary}"


def file_metadata(path: Path) -> tuple[str, str]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return "application/pdf", suffix
    if suffix == ".docx":
        return DOCX_MIME, suffix
    raise SmokeTestError("Upload fixture must be a PDF or DOCX file.")


def report(name: str, passed: bool | None, detail: str) -> None:
    state = "PASS" if passed is True else "FAIL" if passed is False else "SKIP"
    print(f"[{state}] {name}: {detail}")


def run(args: argparse.Namespace) -> int:
    base_url = args.base_url or os.environ.get("RAGBRIDGE_BASE_URL", "")
    token = os.environ.get("RAGBRIDGE_TOKEN", "").strip() or None
    if not base_url:
        raise SmokeTestError("Set RAGBRIDGE_BASE_URL or pass --base-url.")
    client = ApiClient(base_url, token, args.timeout)
    failures = 0

    def check(name: str, condition: bool, detail: str) -> None:
        nonlocal failures
        report(name, condition, detail)
        if not condition:
            failures += 1

    health = client.request("/health", authenticated=False)
    check("API liveness", health.status == 200 and isinstance(health.payload, dict) and health.payload.get("status") == "ok",
          f"HTTP {health.status}; expected status=ok.")

    readiness = client.request("/ready", authenticated=False)
    check("Database readiness", readiness.status == 200 and isinstance(readiness.payload, dict) and readiness.payload.get("status") == "ready",
          f"HTTP {readiness.status}; expected status=ready.")

    missing_auth = client.request("/api/v1/collections", authenticated=False)
    check("Protected route rejects missing token", missing_auth.status == 401,
          f"HTTP {missing_auth.status}; expected HTTP 401.")

    if not token:
        report("Authenticated checks", None, "Set RAGBRIDGE_TOKEN to run authenticated checks.")
        return 1 if failures else 2

    collections_response = client.request("/api/v1/collections")
    if args.expect_auth_failure or args.expect_identity_denied:
        expected_status = 401 if args.expect_auth_failure else 403
        label = "Invalid/expired token rejected" if expected_status == 401 else "Unregistered identity rejected"
        check(label, collections_response.status == expected_status,
              f"HTTP {collections_response.status}; expected HTTP {expected_status}.")
        return 1 if failures else 0

    check("Bearer token accepted", collections_response.status == 200 and isinstance(collections_response.payload, list),
          f"HTTP {collections_response.status}; expected HTTP 200 with a collection list.")
    if collections_response.status != 200 or not isinstance(collections_response.payload, list):
        report("Collection-dependent checks", None, "Could not obtain an authorized collection list.")
        return 1 if failures else 2

    collection_ids: list[str] = []
    for item in collections_response.payload:
        if isinstance(item, dict):
            try:
                collection_ids.append(str(uuid.UUID(str(item.get("id")))))
            except (ValueError, TypeError, AttributeError):
                pass
    report("Collection response schema", len(collection_ids) == len(collections_response.payload),
           f"Received {len(collection_ids)} collection IDs.")

    invalid_query = client.request(
        "/api/v1/query",
        method="POST",
        body=json.dumps({"question": " ", "collection_ids": []}).encode("utf-8"),
        content_type="application/json",
    )
    check("Query schema validation", invalid_query.status == 422,
          f"HTTP {invalid_query.status}; expected HTTP 422 for invalid input.")

    unknown_collection = str(uuid.uuid4())
    unknown_response = client.request(f"/api/v1/collections/{unknown_collection}")
    check("Unknown collection is non-disclosing", unknown_response.status == 404,
          f"HTTP {unknown_response.status}; expected HTTP 404.")

    selected_collection = args.collection_id or (collection_ids[0] if collection_ids else None)
    if args.collection_id:
        try:
            selected_collection = str(uuid.UUID(args.collection_id))
        except ValueError as error:
            raise SmokeTestError("--collection-id must be a UUID.") from error
        if selected_collection not in collection_ids:
            raise SmokeTestError("--collection-id must be returned by this token's collection-list endpoint.")

    if args.question and not args.allow_query:
        raise SmokeTestError("Pass --allow-query to execute a model-backed query.")
    if args.allow_query:
        if not args.question:
            raise SmokeTestError("--allow-query requires --question.")
        if not selected_collection:
            raise SmokeTestError("No readable collection is available for the query.")
        query_response = client.request(
            "/api/v1/query",
            method="POST",
            body=json.dumps({
                "question": args.question,
                "collection_ids": [selected_collection],
                "top_k": args.top_k,
            }).encode("utf-8"),
            content_type="application/json",
        )
        valid_query = (
            query_response.status == 200
            and isinstance(query_response.payload, dict)
            and query_response.payload.get("status") in {"answered", "insufficient_evidence"}
            and isinstance(query_response.payload.get("citations"), list)
        )
        check("Model-backed query", valid_query,
              f"HTTP {query_response.status}; response status={query_response.payload.get('status') if isinstance(query_response.payload, dict) else 'unavailable'}.")
    else:
        report("Model-backed query", None, "Not run; use --allow-query --question to opt in (may incur provider costs).")

    if args.upload_file and not args.allow_upload:
        raise SmokeTestError("Pass --allow-upload to create a document in the target collection.")
    if args.allow_upload:
        if not args.upload_file or not args.collection_id:
            raise SmokeTestError("--allow-upload requires both --upload-file and --collection-id.")
        upload_path = Path(args.upload_file)
        if not upload_path.is_file():
            raise SmokeTestError("Upload fixture does not exist or is not a regular file.")
        mime_type, _ = file_metadata(upload_path)
        payload = upload_path.read_bytes()
        max_bytes = int(os.environ.get("RAGBRIDGE_TEST_MAX_UPLOAD_BYTES", DEFAULT_MAX_UPLOAD_BYTES))
        if not payload or len(payload) > max_bytes:
            raise SmokeTestError(f"Upload fixture must be non-empty and no larger than {max_bytes} bytes.")
        if mime_type == "application/pdf" and b"%PDF-" not in payload[:1024]:
            raise SmokeTestError("PDF fixture does not contain a PDF signature.")
        if mime_type == DOCX_MIME and not payload.startswith(b"PK\x03\x04"):
            raise SmokeTestError("DOCX fixture does not contain a ZIP signature.")
        multipart, content_type = make_multipart("file", upload_path.name, mime_type, payload)
        upload_response = client.request(
            f"/api/v1/collections/{selected_collection}/documents",
            method="POST",
            body=multipart,
            content_type=content_type,
        )
        if args.expect_upload_denied:
            check("Viewer/contributor permission boundary", upload_response.status == 404,
                  f"HTTP {upload_response.status}; expected HTTP 404 for a read-only identity.")
        else:
            accepted = (
                upload_response.status == 202
                and isinstance(upload_response.payload, dict)
                and upload_response.payload.get("status") == "queued"
            )
            check("Document upload accepted", accepted,
                  f"HTTP {upload_response.status}; expected HTTP 202 with queued status.")
            if accepted:
                try:
                    document_id = str(uuid.UUID(str(upload_response.payload.get("document_id"))))
                except (ValueError, TypeError, AttributeError):
                    check("Upload response document ID", False, "Response did not contain a valid document UUID.")
                else:
                    report("Created test document", True, f"document_id={document_id}; status=queued.")
                    if args.poll_seconds > 0:
                        deadline = time.monotonic() + args.poll_seconds
                        latest_status = "queued"
                        while time.monotonic() < deadline:
                            status_response = client.request(f"/api/v1/documents/{document_id}/status")
                            if status_response.status != 200 or not isinstance(status_response.payload, dict):
                                check("Document status endpoint", False, f"HTTP {status_response.status}.")
                                break
                            latest_status = str(status_response.payload.get("status", "unknown"))
                            if latest_status in {"ready", "failed", "deleting"}:
                                break
                            time.sleep(min(2, max(0, deadline - time.monotonic())))
                        report("Ingestion status observation", None,
                               f"Last observed status={latest_status}; queued is not completion.")

    if args.expect_upload_denied and not args.allow_upload:
        raise SmokeTestError("--expect-upload-denied requires --allow-upload with a read-only test token.")
    return 1 if failures else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", help="HTTPS API origin; otherwise RAGBRIDGE_BASE_URL is used.")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    auth_expect = parser.add_mutually_exclusive_group()
    auth_expect.add_argument("--expect-auth-failure", action="store_true",
                             help="Expect an invalid/expired configured token to return HTTP 401.")
    auth_expect.add_argument("--expect-identity-denied", action="store_true",
                             help="Expect a validly signed but unregistered identity to return HTTP 403.")
    parser.add_argument("--collection-id", help="Explicit collection UUID for optional query/upload checks.")
    parser.add_argument("--allow-query", action="store_true",
                        help="Explicitly permit a model-backed query (may incur provider costs).")
    parser.add_argument("--question", help="Question to send when --allow-query is supplied.")
    parser.add_argument("--top-k", type=int, default=5, choices=range(1, 11))
    parser.add_argument("--allow-upload", action="store_true",
                        help="Explicitly permit a document upload (creates a persistent test document).")
    parser.add_argument("--expect-upload-denied", action="store_true",
                        help="Expect HTTP 404 on upload to verify a viewer cannot contribute.")
    parser.add_argument("--upload-file", help="Local PDF/DOCX fixture for the opt-in upload test.")
    parser.add_argument("--poll-seconds", type=int, default=0,
                        help="After upload, observe ingestion status for this many seconds.")
    return parser


if __name__ == "__main__":
    try:
        raise SystemExit(run(build_parser().parse_args()))
    except SmokeTestError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(2) from None
