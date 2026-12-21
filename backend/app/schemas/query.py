"""Public request and response models for grounded queries."""

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class QueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=4000)
    collection_ids: list[uuid.UUID] = Field(min_length=1, max_length=20)
    top_k: int = Field(default=5, ge=1, le=10)

    @field_validator("question")
    @classmethod
    def question_must_contain_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Question must contain non-whitespace text.")
        return normalized

    @field_validator("collection_ids")
    @classmethod
    def collection_ids_must_be_unique(cls, value: list[uuid.UUID]) -> list[uuid.UUID]:
        if len(value) != len(set(value)):
            raise ValueError("Collection IDs must be unique.")
        return value


class QueryCitation(BaseModel):
    document_id: uuid.UUID
    filename: str
    chunk_id: uuid.UUID
    page_number: int | None = None
    section_title: str | None = None
    excerpt: str


class QueryResponse(BaseModel):
    answer: str
    status: Literal["answered", "insufficient_evidence"]
    citations: list[QueryCitation]
    request_id: uuid.UUID
