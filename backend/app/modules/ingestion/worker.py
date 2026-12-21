"""PostgreSQL-backed ingestion queue consumer."""

import asyncio
import logging
import random
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import close_database
from app.db.models import (
    ChunkEmbedding,
    Document,
    DocumentChunk,
    DocumentStatus,
    IngestionJob,
    IngestionJobStatus,
)
from app.db.session import SessionFactory
from app.modules.ingestion.content import (
    CHUNKING_VERSION,
    PARSER_VERSION,
    IngestionFailure,
    chunk_segments,
    extract_document,
)
from app.modules.ingestion.embeddings import (
    EmbeddingProvider,
    GoogleEmbeddingProvider,
    get_embedding_provider,
)
from app.modules.ingestion.files import DocumentStorage, get_document_storage

logger = logging.getLogger(__name__)
MAX_EMBEDDING_BATCH = 32
LOCK_TIMEOUT = timedelta(minutes=5)
ERROR_RETRY_SECONDS = 10


async def claim_next_job(session: AsyncSession) -> uuid.UUID | None:
    now = datetime.now(UTC)
    stale_before = now - LOCK_TIMEOUT
    async with session.begin():
        exhausted = await session.scalars(
            select(IngestionJob).where(
                IngestionJob.status == IngestionJobStatus.PROCESSING,
                IngestionJob.locked_at <= stale_before,
                IngestionJob.attempts >= IngestionJob.max_attempts,
            )
        )
        exhausted_jobs = list(exhausted.all())
        for exhausted_job in exhausted_jobs:
            exhausted_job.status = IngestionJobStatus.FAILED
            exhausted_job.failure_code = "retry_limit_exceeded"
            exhausted_job.locked_at = None
            await session.execute(
                update(Document)
                .where(Document.id == exhausted_job.document_id)
                .values(status=DocumentStatus.FAILED, failure_code="retry_limit_exceeded")
            )

        statement = (
            select(IngestionJob)
            .where(
                IngestionJob.attempts < IngestionJob.max_attempts,
                IngestionJob.available_at <= now,
                or_(
                    IngestionJob.status == IngestionJobStatus.QUEUED,
                    (
                        (IngestionJob.status == IngestionJobStatus.PROCESSING)
                        & (IngestionJob.locked_at <= stale_before)
                    ),
                ),
            )
            .order_by(IngestionJob.available_at, IngestionJob.created_at, IngestionJob.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        candidate = await session.scalar(statement)
        if candidate is None:
            return None
        candidate.status = IngestionJobStatus.PROCESSING
        candidate.attempts += 1
        candidate.locked_at = now
        await session.execute(
            update(Document)
            .where(Document.id == candidate.document_id)
            .values(status=DocumentStatus.PROCESSING, failure_code=None)
        )
        await session.flush()
        return candidate.id


async def _store_failure(
    session: AsyncSession, job_id: uuid.UUID, code: str, *, retryable: bool
) -> None:
    async with session.begin():
        job = await session.scalar(select(IngestionJob).where(IngestionJob.id == job_id))
        if job is None:
            return
        document = await session.scalar(select(Document).where(Document.id == job.document_id))
        if document is None:
            job.status = IngestionJobStatus.FAILED
            job.failure_code = "document_missing"
            job.locked_at = None
            return

        will_retry = retryable and job.attempts < job.max_attempts
        job.failure_code = code
        job.locked_at = None
        if will_retry:
            job.status = IngestionJobStatus.QUEUED
            backoff = min(5 * (2 ** max(job.attempts - 1, 0)) * random.uniform(0.8, 1.2), 60)
            job.available_at = datetime.now(UTC) + timedelta(seconds=backoff)
            document.status = DocumentStatus.PROCESSING
        else:
            job.status = IngestionJobStatus.FAILED
            document.status = DocumentStatus.FAILED
            document.failure_code = code


async def process_job(
    session: AsyncSession,
    job_id: uuid.UUID,
    storage: DocumentStorage,
    embeddings: EmbeddingProvider,
) -> None:
    document = await session.scalar(
        select(Document)
        .join(IngestionJob, IngestionJob.document_id == Document.id)
        .where(IngestionJob.id == job_id)
    )
    await session.commit()
    if document is None:
        await _store_failure(session, job_id, "document_missing", retryable=False)
        return

    try:
        payload = await storage.get(document.storage_key)
        # Parsing is CPU-bound; keep it off the event loop that may also serve the API.
        chunks = await asyncio.to_thread(
            lambda: chunk_segments(extract_document(payload, document.mime_type))
        )
        if not chunks:
            raise IngestionFailure("no_extractable_text")

        vectors: list[list[float]] = []
        for start in range(0, len(chunks), MAX_EMBEDDING_BATCH):
            batch = chunks[start : start + MAX_EMBEDDING_BATCH]
            vectors.extend(await embeddings.embed([chunk.text for chunk in batch]))
        if len(vectors) != len(chunks) or any(len(vector) != 768 for vector in vectors):
            raise IngestionFailure("embedding_response_invalid")

        async with session.begin():
            await session.execute(
                delete(DocumentChunk).where(DocumentChunk.document_id == document.id)
            )
            for chunk, vector in zip(chunks, vectors, strict=True):
                row = DocumentChunk(
                    document_id=document.id,
                    application_id=document.application_id,
                    collection_id=document.collection_id,
                    chunk_index=chunk.index,
                    text=chunk.text,
                    provenance=chunk.provenance,
                )
                session.add(row)
                await session.flush()
                session.add(
                    ChunkEmbedding(
                        chunk_id=row.id,
                        embedding=vector,
                        embedding_model=embeddings.model,
                        embedding_version=embeddings.version,
                        dimensions=768,
                    )
                )
            job = await session.scalar(select(IngestionJob).where(IngestionJob.id == job_id))
            document.status = DocumentStatus.READY
            document.failure_code = None
            document.extra_metadata = {
                **document.extra_metadata,
                "parser_version": PARSER_VERSION,
                "chunking_version": CHUNKING_VERSION,
                "extracted_at": datetime.now(UTC).isoformat(),
            }
            if job is not None:
                job.status = IngestionJobStatus.COMPLETED
                job.failure_code = None
                job.locked_at = None
    except IngestionFailure as error:
        await session.rollback()
        await _store_failure(session, job_id, error.code, retryable=error.retryable)
        logger.warning(
            "Document ingestion failed",
            extra={"document_id": str(document.id), "failure_code": error.code},
        )
    except Exception:
        await session.rollback()
        await _store_failure(session, job_id, "internal_processing_error", retryable=True)
        logger.error(
            "Document ingestion failed",
            extra={
                "document_id": str(document.id),
                "failure_code": "internal_processing_error",
            },
        )


async def process_next_job(
    storage: DocumentStorage | None = None,
    embeddings: EmbeddingProvider | None = None,
) -> bool:
    """Claim and process one queued document; return whether a job was found."""
    storage_adapter = storage or get_document_storage()
    async with SessionFactory() as session:
        job_id = await claim_next_job(session)
        if job_id is None:
            return False
        embedding_provider = embeddings or get_embedding_provider()
        try:
            await process_job(session, job_id, storage_adapter, embedding_provider)
        finally:
            if embeddings is None and isinstance(embedding_provider, GoogleEmbeddingProvider):
                await embedding_provider.close()
    return True


async def run_worker(*, close_database_on_shutdown: bool = True) -> None:
    storage = get_document_storage()
    embeddings = get_embedding_provider()
    try:
        while True:
            try:
                processed = await process_next_job(storage, embeddings)
            except Exception as error:
                # A database or network outage must not stop the queue consumer for good.
                logger.error("Ingestion worker cycle failed: %s", type(error).__name__)
                await asyncio.sleep(ERROR_RETRY_SECONDS)
                continue
            if not processed:
                await asyncio.sleep(2)
    finally:
        if isinstance(embeddings, GoogleEmbeddingProvider):
            await embeddings.close()
        if close_database_on_shutdown:
            await close_database()


if __name__ == "__main__":
    asyncio.run(run_worker())
