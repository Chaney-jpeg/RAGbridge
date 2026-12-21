"""Tests for asynchronous ingestion processing and persisted provenance."""

import io
import uuid
from collections.abc import AsyncIterator, Sequence
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from docx import Document as DocxDocument
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.models import (
    Application,
    ChunkEmbedding,
    Collection,
    Document,
    DocumentChunk,
    DocumentStatus,
    IngestionJob,
    IngestionJobStatus,
    User,
)
from app.modules.ingestion.content import IngestionFailure
from app.modules.ingestion.worker import claim_next_job, process_job


@pytest_asyncio.fixture
async def session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


def create_docx() -> bytes:
    document = DocxDocument()
    document.add_heading("Safety", level=1)
    document.add_paragraph("This course document describes safe operating procedures.")
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


class StorageStub:
    provider_name = "test"

    def __init__(self, content: bytes) -> None:
        self.content = content

    async def put(self, key: str, payload: bytes) -> None:
        return None

    async def get(self, key: str) -> bytes:
        return self.content

    async def delete(self, key: str) -> None:
        return None


class EmbeddingStub:
    model = "test-embedding-model"
    version = "test-v1"

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [[0.01] * 768 for _ in texts]


class RetryOnceEmbeddingStub(EmbeddingStub):
    def __init__(self) -> None:
        self.calls = 0

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls += 1
        if self.calls == 1:
            raise IngestionFailure("embedding_provider_unavailable", retryable=True)
        return await super().embed(texts)


async def create_queued_document(
    session: AsyncSession, *, payload: bytes, mime_type: str
) -> Document:
    application = Application(id=uuid.uuid4(), name="Host", slug=f"host-{uuid.uuid4()}")
    user = User(id=uuid.uuid4(), application_id=application.id, external_subject_id="user-1")
    collection = Collection(id=uuid.uuid4(), application_id=application.id, name="Course")
    document = Document(
        id=uuid.uuid4(),
        application_id=application.id,
        collection_id=collection.id,
        uploaded_by_user_id=user.id,
        filename="course.docx",
        mime_type=mime_type,
        file_size=len(payload),
        storage_provider="test",
        storage_key=f"{application.id}/{uuid.uuid4()}.docx",
        checksum="checksum",
        status=DocumentStatus.QUEUED,
    )
    job = IngestionJob(
        id=uuid.uuid4(),
        document_id=document.id,
        status=IngestionJobStatus.QUEUED,
        attempts=0,
        max_attempts=3,
    )
    session.add_all([application, user, collection, document, job])
    await session.commit()
    return document


@pytest.mark.asyncio
async def test_worker_persists_chunks_vectors_and_source_provenance(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    mime_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    async with session_factory() as session:
        document = await create_queued_document(session, payload=create_docx(), mime_type=mime_type)
        job_id = await claim_next_job(session)
        assert job_id is not None
        await process_job(session, job_id, StorageStub(create_docx()), EmbeddingStub())

        stored_document = await session.get(Document, document.id)
        chunks = list(
            await session.scalars(
                select(DocumentChunk).where(DocumentChunk.document_id == document.id)
            )
        )
        vectors = list(await session.scalars(select(ChunkEmbedding)))
        job = await session.get(IngestionJob, job_id)

    assert stored_document is not None and stored_document.status == DocumentStatus.READY
    assert job is not None and job.status == IngestionJobStatus.COMPLETED
    assert len(chunks) == len(vectors) == 1
    assert chunks[0].provenance[0]["title"] == "Safety"
    assert vectors[0].embedding_model == "test-embedding-model"
    assert len(vectors[0].embedding) == 768


@pytest.mark.asyncio
async def test_worker_records_safe_failure_code_for_invalid_document(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    mime_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    async with session_factory() as session:
        document = await create_queued_document(
            session, payload=b"PK\x03\x04invalid", mime_type=mime_type
        )
        job_id = await claim_next_job(session)
        assert job_id is not None
        await process_job(session, job_id, StorageStub(b"PK\x03\x04invalid"), EmbeddingStub())
        stored_document = await session.get(Document, document.id)
        job = await session.get(IngestionJob, job_id)

    assert stored_document is not None and stored_document.status == DocumentStatus.FAILED
    assert stored_document.failure_code == "document_parse_failed"
    assert job is not None and job.status == IngestionJobStatus.FAILED
    assert job.failure_code == "document_parse_failed"


@pytest.mark.asyncio
async def test_worker_retries_transient_embedding_failures(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    mime_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    embedding_provider = RetryOnceEmbeddingStub()
    async with session_factory() as session:
        document = await create_queued_document(session, payload=create_docx(), mime_type=mime_type)
        job_id = await claim_next_job(session)
        assert job_id is not None
        await process_job(session, job_id, StorageStub(create_docx()), embedding_provider)
        job = await session.get(IngestionJob, job_id)
        assert job is not None and job.status == IngestionJobStatus.QUEUED
        assert job.attempts == 1
        job.available_at = datetime.now(UTC)
        await session.commit()

        next_job_id = await claim_next_job(session)
        assert next_job_id == job_id
        await process_job(session, job_id, StorageStub(create_docx()), embedding_provider)
        stored_document = await session.get(Document, document.id)
        job = await session.get(IngestionJob, job_id)

    assert stored_document is not None and stored_document.status == DocumentStatus.READY
    assert job is not None and job.status == IngestionJobStatus.COMPLETED
    assert job.attempts == 2
