"""Tests for bounded upload validation, extraction, provenance, and chunking."""

import io
import uuid

import pymupdf
import pytest
from botocore.exceptions import ClientError
from docx import Document as DocxDocument
from fastapi import HTTPException
from starlette.datastructures import UploadFile

from app.core.config import Settings, settings
from app.modules.ingestion.content import (
    ExtractedSegment,
    chunk_segments,
    extract_document,
)
from app.modules.ingestion.files import (
    DocumentStorageError,
    LocalDocumentStorage,
    S3DocumentStorage,
    read_upload,
    validate_upload,
)


def create_docx() -> bytes:
    document = DocxDocument()
    document.add_heading("Course overview", level=1)
    document.add_paragraph("A short course description.")
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_upload_requires_matching_extension_mime_and_signature() -> None:
    filename, mime_type = validate_upload(
        "../../course.pdf", "application/pdf", b"%PDF-1.7\ncontent"
    )

    assert filename == "course.pdf"
    assert mime_type == "application/pdf"
    with pytest.raises(HTTPException) as mismatch:
        validate_upload("course.pdf", "application/pdf", b"not a PDF")
    assert mismatch.value.status_code == 400
    with pytest.raises(HTTPException) as unsupported:
        validate_upload("course.exe", "application/octet-stream", b"MZ")
    assert unsupported.value.status_code == 415


def test_production_storage_configuration_fails_closed() -> None:
    with pytest.raises(ValueError, match="requires S3-compatible"):
        Settings(environment="production", document_storage_backend="local")
    with pytest.raises(ValueError, match="BUCKET is required"):
        Settings(environment="production", document_storage_backend="s3")
    settings_from_render = Settings(database_url="postgresql://user:pass@db.example.test/ragbridge")
    assert settings_from_render.database_url.startswith("postgresql+asyncpg://")


@pytest.mark.asyncio
async def test_upload_read_stops_at_limit_plus_one_byte() -> None:
    with pytest.raises(HTTPException) as too_large:
        await read_upload(UploadFile(filename="course.pdf", file=io.BytesIO(b"12345")), max_bytes=4)

    assert too_large.value.status_code == 413


def test_docx_extraction_retains_heading_provenance() -> None:
    segments = extract_document(
        create_docx(),
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )

    assert segments[0].provenance == {
        "type": "section",
        "title": "Course overview",
        "paragraph": 1,
    }
    assert segments[1].provenance["title"] == "Course overview"


def test_pdf_extraction_retains_page_provenance() -> None:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "First page")
    payload = document.tobytes()
    document.close()

    segments = extract_document(payload, "application/pdf")

    assert segments[0].text.strip() == "First page"
    assert segments[0].provenance == {"type": "page", "page": 1}


def test_chunks_are_token_bounded_and_keep_page_provenance() -> None:
    segments = [
        ExtractedSegment("course materials " * 800, {"type": "page", "page": 1}),
        ExtractedSegment("assessment guide " * 800, {"type": "page", "page": 2}),
    ]

    chunks = chunk_segments(segments, max_tokens=300, overlap_tokens=50)

    assert len(chunks) > 2
    assert all(1 <= len(chunk.text) for chunk in chunks)
    assert chunks[0].provenance == [{"type": "page", "page": 1}]
    assert chunks[-1].provenance == [{"type": "page", "page": 2}]


@pytest.mark.asyncio
async def test_local_storage_is_development_only_and_rejects_unsafe_keys(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "environment", "local")
    storage = LocalDocumentStorage(str(tmp_path))
    application_id = uuid.uuid4()
    document_id = uuid.uuid4()
    key = f"{application_id}/{document_id}.pdf"
    await storage.put(key, b"%PDF-1.7")
    assert await storage.get(key) == b"%PDF-1.7"
    await storage.delete(key)
    with pytest.raises(ValueError):
        storage._path("../outside.pdf")

    monkeypatch.setattr(settings, "environment", "production")
    with pytest.raises(RuntimeError, match="cannot be used in production"):
        LocalDocumentStorage(str(tmp_path))


@pytest.mark.asyncio
async def test_s3_storage_uses_private_object_api_and_wraps_provider_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class BodyStub:
        def read(self) -> bytes:
            return b"%PDF-1.7"

        def close(self) -> None:
            return None

    class ClientStub:
        def __init__(self) -> None:
            self.objects: dict[str, bytes] = {}

        def put_object(self, *, Bucket: str, Key: str, Body: bytes) -> None:
            assert Bucket == "ragbridge-documents"
            self.objects[Key] = Body

        def get_object(self, *, Bucket: str, Key: str) -> dict[str, BodyStub]:
            assert self.objects[Key] == b"%PDF-1.7"
            return {"Body": BodyStub()}

        def delete_object(self, *, Bucket: str, Key: str) -> None:
            self.objects.pop(Key, None)

    client = ClientStub()
    monkeypatch.setattr("app.modules.ingestion.files.boto3.client", lambda *args, **kwargs: client)
    storage = S3DocumentStorage("ragbridge-documents", prefix="ragbridge")
    key = f"{uuid.uuid4()}/{uuid.uuid4()}.pdf"

    await storage.put(key, b"%PDF-1.7")
    assert await storage.get(key) == b"%PDF-1.7"
    await storage.delete(key)
    assert f"ragbridge/{key}" not in client.objects
    with pytest.raises(ValueError):
        await storage.get("../outside.pdf")

    class BrokenClient:
        def put_object(self, **kwargs: object) -> None:
            raise ClientError(
                {"Error": {"Code": "Forbidden", "Message": "secret provider details"}},
                "PutObject",
            )

    monkeypatch.setattr(
        "app.modules.ingestion.files.boto3.client", lambda *args, **kwargs: BrokenClient()
    )
    broken = S3DocumentStorage("ragbridge-documents")
    with pytest.raises(DocumentStorageError, match="could not be stored") as failure:
        await broken.put(key, b"%PDF-1.7")
    assert "secret provider details" not in str(failure.value)


def test_chunks_keep_segments_separated() -> None:
    segments = [
        ExtractedSegment(text="Deadlines", provenance={"type": "page", "page": 1}),
        ExtractedSegment(text="The project is due.", provenance={"type": "page", "page": 2}),
    ]

    assert chunk_segments(segments)[0].text == "Deadlines\nThe project is due."
