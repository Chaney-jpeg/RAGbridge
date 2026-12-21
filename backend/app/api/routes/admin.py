"""Application-administrator operational summaries."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select

from app.api.dependencies import CurrentIdentity, DatabaseSession
from app.db.models import AuditEvent, Document, QueryLog
from app.modules.auth.identity import AuthenticatedIdentity
from app.modules.auth.policy import is_application_administrator
from app.schemas.admin import (
    AdminAuditSummary,
    AdminDocumentSummary,
    AdminQuerySummary,
)

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


async def require_application_admin(
    identity: CurrentIdentity,
    session: DatabaseSession,
) -> AuthenticatedIdentity:
    if not await is_application_administrator(session, identity):
        raise HTTPException(status_code=404, detail="Resource not found.")
    return identity


ApplicationAdmin = Annotated[AuthenticatedIdentity, Depends(require_application_admin)]


@router.get("/documents", response_model=list[AdminDocumentSummary])
async def list_document_operations(
    identity: ApplicationAdmin,
    session: DatabaseSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[AdminDocumentSummary]:
    rows = await session.scalars(
        select(Document)
        .where(Document.application_id == identity.application_id)
        .order_by(Document.created_at.desc(), Document.id)
        .limit(limit)
    )
    return [
        AdminDocumentSummary(
            document_id=document.id,
            collection_id=document.collection_id,
            filename=document.filename,
            status=document.status.value,
            failure_code=document.failure_code,
            created_at=document.created_at,
            updated_at=document.updated_at,
        )
        for document in rows
    ]


@router.get("/queries", response_model=list[AdminQuerySummary])
async def list_query_operations(
    identity: ApplicationAdmin,
    session: DatabaseSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[AdminQuerySummary]:
    rows = await session.scalars(
        select(QueryLog)
        .where(QueryLog.application_id == identity.application_id)
        .order_by(QueryLog.created_at.desc(), QueryLog.id)
        .limit(limit)
    )
    return [
        AdminQuerySummary(
            request_id=query.request_id,
            user_id=query.user_id,
            question_hash=query.question_hash,
            collection_ids=query.collection_ids,
            retrieved_chunk_ids=query.retrieved_chunk_ids,
            latency_ms=query.latency_ms,
            model_id=query.model_id,
            status=query.status,
            created_at=query.created_at,
        )
        for query in rows
    ]


@router.get("/audit-events", response_model=list[AdminAuditSummary])
async def list_audit_events(
    identity: ApplicationAdmin,
    session: DatabaseSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[AdminAuditSummary]:
    rows = await session.scalars(
        select(AuditEvent)
        .where(AuditEvent.application_id == identity.application_id)
        .order_by(AuditEvent.created_at.desc(), AuditEvent.id)
        .limit(limit)
    )
    return [
        AdminAuditSummary(
            event_id=event.id,
            actor_user_id=event.actor_user_id,
            action=event.action,
            resource_type=event.resource_type,
            resource_id=event.resource_id,
            outcome=event.outcome,
            safe_metadata=event.safe_metadata,
            created_at=event.created_at,
        )
        for event in rows
    ]
