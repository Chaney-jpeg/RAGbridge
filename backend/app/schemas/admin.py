"""Bounded, application-administrator operational views."""

import uuid
from datetime import datetime

from pydantic import BaseModel


class AdminDocumentSummary(BaseModel):
    document_id: uuid.UUID
    collection_id: uuid.UUID
    filename: str
    status: str
    failure_code: str | None
    created_at: datetime
    updated_at: datetime


class AdminQuerySummary(BaseModel):
    request_id: uuid.UUID
    user_id: uuid.UUID
    question_hash: str | None
    collection_ids: list[str]
    retrieved_chunk_ids: list[str]
    latency_ms: int
    model_id: str | None
    status: str
    created_at: datetime


class AdminAuditSummary(BaseModel):
    event_id: uuid.UUID
    actor_user_id: uuid.UUID | None
    action: str
    resource_type: str
    resource_id: uuid.UUID
    outcome: str
    safe_metadata: dict[str, object]
    created_at: datetime
