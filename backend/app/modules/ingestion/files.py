"""Upload validation and document storage adapters."""

import asyncio
import re
import uuid
from pathlib import Path
from typing import Any, Protocol

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import HTTPException, UploadFile

from app.core.config import REPOSITORY_ROOT, settings

PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
ALLOWED_TYPES = {
    ".pdf": (PDF_MIME, b"%PDF-"),
    ".docx": (DOCX_MIME, b"PK\x03\x04"),
}


def validate_upload(
    filename: str | None, content_type: str | None, payload: bytes
) -> tuple[str, str]:
    """Validate extension, declared MIME type, and file signature."""
    normalized_name = (filename or "").replace("\\", "/").split("/")[-1].strip()
    normalized_name = "".join(
        character for character in normalized_name if character >= " " and character != "\x7f"
    )
    if not normalized_name or len(normalized_name) > 255:
        raise HTTPException(status_code=400, detail="A valid filename is required.")

    extension = Path(normalized_name).suffix.lower()
    expected = ALLOWED_TYPES.get(extension)
    if expected is None:
        raise HTTPException(status_code=415, detail="Only PDF and DOCX files are supported.")

    expected_mime, signature = expected
    has_signature = (
        signature in payload[:1024] if extension == ".pdf" else payload.startswith(signature)
    )
    if content_type != expected_mime or not has_signature:
        raise HTTPException(status_code=400, detail="The file content does not match its type.")
    if not payload:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    return normalized_name, expected_mime


async def read_upload(upload: UploadFile, max_bytes: int) -> bytes:
    """Read at most the configured limit plus one byte from an uploaded stream."""
    payload = await upload.read(max_bytes + 1)
    if len(payload) > max_bytes:
        raise HTTPException(status_code=413, detail="The uploaded file exceeds the size limit.")
    return payload


class DocumentStorage(Protocol):
    provider_name: str

    async def put(self, key: str, payload: bytes) -> None: ...

    async def get(self, key: str) -> bytes: ...

    async def delete(self, key: str) -> None: ...


class DocumentStorageError(Exception):
    """Safe storage adapter error; underlying provider details are not exposed."""


def _validate_storage_key(key: str) -> None:
    if not re.fullmatch(r"[a-f0-9-]{36}/[a-f0-9-]{36}\.(pdf|docx)", key):
        raise ValueError("Invalid document storage key.")


class LocalDocumentStorage:
    """Local-only storage adapter for development; never considered production durable."""

    provider_name = "local"

    def __init__(self, directory: str) -> None:
        if settings.environment.lower() in {"production", "prod"}:
            raise RuntimeError("Local document storage cannot be used in production.")
        configured = Path(directory)
        self.root = (
            (REPOSITORY_ROOT / configured).resolve()
            if not configured.is_absolute()
            else configured.resolve()
        )

    def _path(self, key: str) -> Path:
        _validate_storage_key(key)
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("Invalid document storage key.")
        return path

    async def put(self, key: str, payload: bytes) -> None:
        path = self._path(key)
        await asyncio.to_thread(path.parent.mkdir, parents=True, exist_ok=True)
        await asyncio.to_thread(path.write_bytes, payload)

    async def get(self, key: str) -> bytes:
        return await asyncio.to_thread(self._path(key).read_bytes)

    async def delete(self, key: str) -> None:
        path = self._path(key)
        if path.exists():
            await asyncio.to_thread(path.unlink)


class S3DocumentStorage:
    """S3-compatible object storage for durable production document files."""

    provider_name = "s3"

    def __init__(
        self,
        bucket: str,
        *,
        region: str | None = None,
        endpoint_url: str | None = None,
        prefix: str = "",
    ) -> None:
        if not bucket.strip():
            raise RuntimeError("S3 document storage requires a bucket name.")
        self.bucket = bucket
        self.prefix = prefix.strip("/")
        self.client: Any = boto3.client(
            "s3",
            region_name=region or None,
            endpoint_url=endpoint_url or None,
        )

    def _object_key(self, key: str) -> str:
        _validate_storage_key(key)
        return f"{self.prefix}/{key}" if self.prefix else key

    async def put(self, key: str, payload: bytes) -> None:
        try:
            await asyncio.to_thread(
                self.client.put_object,
                Bucket=self.bucket,
                Key=self._object_key(key),
                Body=payload,
            )
        except (BotoCoreError, ClientError, OSError) as error:
            raise DocumentStorageError("Document object could not be stored.") from error

    def _get_object(self, key: str) -> bytes:
        response = self.client.get_object(Bucket=self.bucket, Key=self._object_key(key))
        body = response["Body"]
        try:
            payload = body.read()
            if not isinstance(payload, bytes):
                raise DocumentStorageError("Document object returned an invalid payload.")
            return payload
        finally:
            body.close()

    async def get(self, key: str) -> bytes:
        try:
            return await asyncio.to_thread(self._get_object, key)
        except (BotoCoreError, ClientError, OSError) as error:
            if isinstance(error, ValueError):
                raise
            raise DocumentStorageError("Document object could not be read.") from error

    async def delete(self, key: str) -> None:
        try:
            await asyncio.to_thread(
                self.client.delete_object,
                Bucket=self.bucket,
                Key=self._object_key(key),
            )
        except (BotoCoreError, ClientError, OSError) as error:
            raise DocumentStorageError("Document object could not be deleted.") from error


def get_document_storage() -> DocumentStorage:
    """Select local development or durable S3-compatible storage."""
    backend = settings.document_storage_backend.lower()
    if backend == "local":
        return LocalDocumentStorage(settings.document_storage_dir)
    if backend == "s3":
        return S3DocumentStorage(
            settings.document_storage_bucket or "",
            region=settings.document_storage_region,
            endpoint_url=settings.document_storage_endpoint_url,
            prefix=settings.document_storage_prefix,
        )
    raise RuntimeError("Configured document storage provider is not implemented.")


def make_storage_key(application_id: uuid.UUID, document_id: uuid.UUID, extension: str) -> str:
    if extension not in {".pdf", ".docx"}:
        raise ValueError("Unsupported document extension.")
    return f"{application_id}/{document_id}{extension}"
