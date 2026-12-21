"""Authorized document upload and ingestion status endpoints."""

import hashlib
import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import and_, or_, select
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import CurrentIdentity, DatabaseSession
from app.core.config import settings
from app.db.models import (
    AuditEvent,
    CollectionMembership,
    Document,
    DocumentStatus,
    IngestionJob,
    IngestionJobStatus,
)
from app.modules.auth.policy import (
    READ_ROLES,
    CollectionPermission,
    application_admin_exists,
    get_authorized_collection,
)
from app.modules.ingestion.files import (
    DocumentStorageError,
    get_document_storage,
    make_storage_key,
    read_upload,
    validate_upload,
)
from app.schemas.documents import (
    DocumentAcceptedResponse,
    DocumentStatusResponse,
    DocumentSummary,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["documents"])


@router.post(
    "/collections/{collection_id}/documents",
    response_model=DocumentAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def upload_document(
    collection_id: uuid.UUID,
    identity: CurrentIdentity,
    session: DatabaseSession,
    response: Response,
    file: Annotated[UploadFile, File()],
) -> DocumentAcceptedResponse:
    collection = await get_authorized_collection(
        session,
        identity,
        collection_id,
        CollectionPermission.CONTRIBUTE,
    )
    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found.")

    payload = await read_upload(file, settings.max_upload_bytes)
    filename, mime_type = validate_upload(file.filename, file.content_type, payload)
    extension = filename.rsplit(".", 1)[-1].lower()
    document_id = uuid.uuid4()
    storage_key = make_storage_key(identity.application_id, document_id, f".{extension}")
    try:
        storage = get_document_storage()
    except RuntimeError as error:
        raise HTTPException(
            status_code=503, detail="Document storage is not configured."
        ) from error
    try:
        await storage.put(storage_key, payload)
    except (OSError, DocumentStorageError) as error:
        try:
            await storage.delete(storage_key)
        except (OSError, DocumentStorageError):
            logger.warning(
                "Failed to clean up an incomplete document upload",
                extra={"document_id": str(document_id)},
            )
        raise HTTPException(status_code=503, detail="Document storage is unavailable.") from error

    document = Document(
        id=document_id,
        application_id=identity.application_id,
        collection_id=collection_id,
        uploaded_by_user_id=identity.user_id,
        filename=filename,
        mime_type=mime_type,
        file_size=len(payload),
        storage_provider=storage.provider_name,
        storage_key=storage_key,
        checksum=hashlib.sha256(payload).hexdigest(),
        status=DocumentStatus.QUEUED,
    )
    job = IngestionJob(
        document_id=document_id,
        status=IngestionJobStatus.QUEUED,
        attempts=0,
        max_attempts=3,
    )
    audit_event = AuditEvent(
        application_id=identity.application_id,
        actor_user_id=identity.user_id,
        action="document.upload",
        resource_type="document",
        resource_id=document_id,
        outcome="accepted",
        safe_metadata={
            "collection_id": str(collection_id),
            "file_size": len(payload),
            "mime_type": mime_type,
        },
    )
    session.add_all([document, job, audit_event])
    try:
        await session.commit()
    except SQLAlchemyError as error:
        await session.rollback()
        try:
            await storage.delete(storage_key)
        except (OSError, DocumentStorageError):
            logger.warning(
                "Failed to clean up an unregistered document",
                extra={"document_id": str(document_id)},
            )
        raise HTTPException(
            status_code=503, detail="Document could not be queued for processing."
        ) from error

    response.headers["Location"] = f"/api/v1/documents/{document_id}/status"
    return DocumentAcceptedResponse(document_id=document_id, status=document.status)


@router.get(
    "/collections/{collection_id}/documents",
    response_model=list[DocumentSummary],
)
async def list_collection_documents(
    collection_id: uuid.UUID,
    identity: CurrentIdentity,
    session: DatabaseSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> list[DocumentSummary]:
    """List a readable collection's documents, newest first."""
    collection = await get_authorized_collection(
        session, identity, collection_id, CollectionPermission.READ
    )
    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found.")
    rows = await session.scalars(
        select(Document)
        .where(
            Document.application_id == identity.application_id,
            Document.collection_id == collection_id,
        )
        .order_by(Document.created_at.desc(), Document.id)
        .limit(limit)
    )
    return [
        DocumentSummary(
            document_id=document.id,
            filename=document.filename,
            status=document.status,
            failure_code=document.failure_code,
            created_at=document.created_at,
            updated_at=document.updated_at,
        )
        for document in rows
    ]


@router.get(
    "/documents/{document_id}/status",
    response_model=DocumentStatusResponse,
)
async def get_document_status(
    document_id: uuid.UUID,
    identity: CurrentIdentity,
    session: DatabaseSession,
) -> DocumentStatusResponse:
    document = await session.scalar(
        select(Document)
        .outerjoin(
            CollectionMembership,
            and_(
                CollectionMembership.collection_id == Document.collection_id,
                CollectionMembership.application_id == identity.application_id,
                CollectionMembership.user_id == identity.user_id,
            ),
        )
        .where(
            Document.id == document_id,
            Document.application_id == identity.application_id,
            or_(
                CollectionMembership.role.in_(READ_ROLES),
                application_admin_exists(identity),
            ),
        )
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return DocumentStatusResponse(
        document_id=document.id,
        status=document.status,
        failure_code=document.failure_code,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )
