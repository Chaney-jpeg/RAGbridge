"""Document upload and ingestion status response models."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.db.models import DocumentStatus


class DocumentAcceptedResponse(BaseModel):
    document_id: uuid.UUID
    status: DocumentStatus


class DocumentStatusResponse(BaseModel):
    document_id: uuid.UUID
    status: DocumentStatus
    progress: None = None
    failure_code: str | None
    created_at: datetime
    updated_at: datetime
