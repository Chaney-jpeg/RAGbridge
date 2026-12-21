"""Document upload and ingestion status response models."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.db.models import DocumentStatus


class DocumentAcceptedResponse(BaseModel):
    document_id: uuid.UUID
    status: DocumentStatus


class DocumentSummary(BaseModel):
    document_id: uuid.UUID
    filename: str
    status: DocumentStatus
    failure_code: str | None
    created_at: datetime
    updated_at: datetime


class DocumentStatusResponse(BaseModel):
    document_id: uuid.UUID
    status: DocumentStatus
    progress: None = None
    failure_code: str | None
    created_at: datetime
    updated_at: datetime
