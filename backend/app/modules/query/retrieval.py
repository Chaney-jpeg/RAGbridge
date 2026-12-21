"""Application- and membership-filtered pgvector retrieval."""

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Select, and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    EMBEDDING_DIMENSIONS,
    ChunkEmbedding,
    CollectionMembership,
    Document,
    DocumentChunk,
    DocumentStatus,
)
from app.modules.auth.identity import AuthenticatedIdentity
from app.modules.auth.policy import READ_ROLES, application_admin_exists


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    filename: str
    text: str
    provenance: list[dict[str, Any]]
    distance: float


def build_retrieval_statement(
    identity: AuthenticatedIdentity,
    collection_ids: list[uuid.UUID],
    query_vector: list[float],
    *,
    embedding_model: str,
    embedding_version: str,
    top_k: int,
) -> Select[tuple[DocumentChunk, Document, Any]]:
    """Build a vector search whose SQL predicate enforces tenant and membership ACLs."""
    if len(query_vector) != EMBEDDING_DIMENSIONS:
        raise ValueError("Query vector has an incompatible dimension.")
    if not collection_ids or not 1 <= top_k <= 10:
        raise ValueError("Retrieval scope and top_k must be bounded.")

    distance = ChunkEmbedding.embedding.cosine_distance(query_vector).label("distance")
    return (
        select(DocumentChunk, Document, distance)
        .join(ChunkEmbedding, ChunkEmbedding.chunk_id == DocumentChunk.id)
        .join(
            Document,
            (Document.id == DocumentChunk.document_id)
            & (Document.application_id == DocumentChunk.application_id)
            & (Document.collection_id == DocumentChunk.collection_id),
        )
        .outerjoin(
            CollectionMembership,
            and_(
                CollectionMembership.collection_id == DocumentChunk.collection_id,
                CollectionMembership.application_id == DocumentChunk.application_id,
                CollectionMembership.user_id == identity.user_id,
            ),
        )
        .where(
            DocumentChunk.application_id == identity.application_id,
            Document.application_id == identity.application_id,
            or_(
                CollectionMembership.role.in_(READ_ROLES),
                application_admin_exists(identity),
            ),
            DocumentChunk.collection_id.in_(collection_ids),
            Document.collection_id.in_(collection_ids),
            Document.status == DocumentStatus.READY,
            ChunkEmbedding.embedding_model == embedding_model,
            ChunkEmbedding.embedding_version == embedding_version,
            ChunkEmbedding.dimensions == EMBEDDING_DIMENSIONS,
        )
        .order_by(distance)
        .limit(top_k)
    )


async def retrieve_chunks(
    session: AsyncSession,
    identity: AuthenticatedIdentity,
    collection_ids: list[uuid.UUID],
    query_vector: list[float],
    *,
    embedding_model: str,
    embedding_version: str,
    top_k: int,
) -> list[RetrievedChunk]:
    statement = build_retrieval_statement(
        identity,
        collection_ids,
        query_vector,
        embedding_model=embedding_model,
        embedding_version=embedding_version,
        top_k=top_k,
    )
    rows = (await session.execute(statement)).all()
    return [
        RetrievedChunk(
            chunk_id=chunk.id,
            document_id=document.id,
            filename=document.filename,
            text=chunk.text,
            provenance=chunk.provenance,
            distance=float(distance),
        )
        for chunk, document, distance in rows
    ]
