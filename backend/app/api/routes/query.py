"""Collection-scoped semantic search and grounded answer API."""

import logging
import time
import uuid

import tiktoken
from fastapi import APIRouter, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import and_, or_, select

from app.api.dependencies import CurrentIdentity, DatabaseSession
from app.core.config import settings
from app.db.models import EMBEDDING_DIMENSIONS, Collection, CollectionMembership
from app.modules.auth.policy import READ_ROLES, application_admin_exists
from app.modules.ingestion.content import IngestionFailure
from app.modules.ingestion.embeddings import (
    EmbeddingProvider,
    GoogleEmbeddingProvider,
    get_embedding_provider,
)
from app.modules.query.generation import (
    EvidencePassage,
    GenerationFailure,
    GenerationProvider,
    GoogleGenerationProvider,
    ModelAnswer,
    get_generation_provider,
)
from app.modules.query.retrieval import RetrievedChunk, retrieve_chunks
from app.modules.query.telemetry import record_query
from app.schemas.query import QueryCitation, QueryRequest, QueryResponse

router = APIRouter(prefix="/api/v1", tags=["query"])
logger = logging.getLogger(__name__)
ABSTENTION = (
    "I could not find enough information in the materials you can access to answer that question."
)


def _fit_context(
    chunks: list[RetrievedChunk], token_budget: int, *, reserved_tokens: int = 0
) -> list[tuple[RetrievedChunk, str]]:
    encoding = tiktoken.get_encoding("cl100k_base")
    selected: list[tuple[RetrievedChunk, str]] = []
    remaining = max(token_budget - reserved_tokens, 0)
    for chunk in chunks:
        if remaining <= 0:
            break
        tokens = encoding.encode(chunk.text)
        if not tokens:
            continue
        excerpt_tokens = tokens[:remaining]
        excerpt = encoding.decode(excerpt_tokens).strip()
        if excerpt:
            selected.append((chunk, excerpt))
            remaining -= len(excerpt_tokens)
    return selected


def _make_citation(chunk: RetrievedChunk, excerpt: str) -> QueryCitation:
    page_number: int | None = None
    section_title: str | None = None
    for source in chunk.provenance:
        page = source.get("page")
        title = source.get("title")
        if page_number is None and isinstance(page, int):
            page_number = page
        if section_title is None and isinstance(title, str):
            section_title = title
    return QueryCitation(
        document_id=chunk.document_id,
        filename=chunk.filename,
        chunk_id=chunk.chunk_id,
        page_number=page_number,
        section_title=section_title,
        excerpt=excerpt[:500],
    )


def validate_model_answer(answer: ModelAnswer, citation_ids: set[str]) -> tuple[str, list[str]]:
    """Allow only grounded responses citing known passages; otherwise abstain."""
    if answer.insufficient_evidence or not answer.answer.strip() or not answer.citation_ids:
        return ABSTENTION, []
    if any(item not in citation_ids for item in answer.citation_ids):
        return ABSTENTION, []
    return answer.answer.strip(), list(dict.fromkeys(answer.citation_ids))


def _error_response(
    request_id: uuid.UUID, code: str, message: str, status_code: int
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        headers={"X-Request-ID": str(request_id)},
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": str(request_id),
            }
        },
    )


@router.post("/query", response_model=QueryResponse)
async def query(
    body: QueryRequest,
    identity: CurrentIdentity,
    session: DatabaseSession,
    response: Response,
) -> QueryResponse | JSONResponse:
    request_id = uuid.uuid4()
    response.headers["X-Request-ID"] = str(request_id)
    started = time.perf_counter()

    memberships = await session.scalars(
        select(Collection.id)
        .outerjoin(
            CollectionMembership,
            and_(
                CollectionMembership.collection_id == Collection.id,
                CollectionMembership.application_id == identity.application_id,
                CollectionMembership.user_id == identity.user_id,
            ),
        )
        .where(
            Collection.application_id == identity.application_id,
            Collection.id.in_(body.collection_ids),
            or_(
                CollectionMembership.role.in_(READ_ROLES),
                application_admin_exists(identity),
            ),
        )
    )
    if set(memberships.all()) != set(body.collection_ids):
        logger.info(
            "Grounded query denied",
            extra={
                "request_id": str(request_id),
                "application_id": str(identity.application_id),
            },
        )
        return _error_response(
            request_id,
            "NOT_FOUND",
            "One or more collections were not found.",
            status.HTTP_404_NOT_FOUND,
        )

    embedding_provider: EmbeddingProvider = get_embedding_provider()
    generation_provider: GenerationProvider | None = None
    try:
        query_vector = await embedding_provider.embed_query(body.question)
        if len(query_vector) != EMBEDDING_DIMENSIONS:
            return _error_response(
                request_id,
                "EMBEDDING_FAILED",
                "Query embedding is unavailable.",
                status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        chunks = await retrieve_chunks(
            session,
            identity,
            body.collection_ids,
            query_vector,
            embedding_model=embedding_provider.model,
            embedding_version=embedding_provider.version,
            top_k=body.top_k,
        )
        await session.commit()
        query_token_count = len(tiktoken.get_encoding("cl100k_base").encode(body.question))
        context = _fit_context(
            chunks,
            settings.query_context_token_budget,
            reserved_tokens=query_token_count + 300,
        )
        if not context:
            await record_query(
                session,
                identity=identity,
                request_id=request_id,
                question=body.question,
                collection_ids=body.collection_ids,
                retrieved_chunk_ids=[],
                latency_ms=round((time.perf_counter() - started) * 1000),
                model_id=embedding_provider.model,
                outcome="insufficient_evidence",
            )
            logger.info(
                "Grounded query completed",
                extra={
                    "request_id": str(request_id),
                    "retrieved_count": 0,
                    "latency_ms": round((time.perf_counter() - started) * 1000),
                },
            )
            response.headers["X-Request-ID"] = str(request_id)
            return QueryResponse(
                answer=ABSTENTION,
                status="insufficient_evidence",
                citations=[],
                request_id=request_id,
            )

        evidence = [
            EvidencePassage(citation_id=f"c{index}", text=excerpt)
            for index, (_, excerpt) in enumerate(context, start=1)
        ]
        generation_provider = get_generation_provider()
        model_answer = await generation_provider.answer(body.question, evidence)
        answer_text, cited_ids = validate_model_answer(
            model_answer, {item.citation_id for item in evidence}
        )
        citations_by_id = {
            item.citation_id: _make_citation(context[index][0], context[index][1])
            for index, item in enumerate(evidence)
        }
        citations = [citations_by_id[item] for item in cited_ids]
        outcome = "answered" if citations else "insufficient_evidence"
        await record_query(
            session,
            identity=identity,
            request_id=request_id,
            question=body.question,
            collection_ids=body.collection_ids,
            retrieved_chunk_ids=[chunk.chunk_id for chunk, _ in context],
            latency_ms=round((time.perf_counter() - started) * 1000),
            model_id=generation_provider.model,
            outcome=outcome,
        )
        logger.info(
            "Grounded query completed",
            extra={
                "request_id": str(request_id),
                "retrieved_count": len(context),
                "citation_count": len(citations),
                "generation_model": generation_provider.model,
                "latency_ms": round((time.perf_counter() - started) * 1000),
            },
        )
        response.headers["X-Request-ID"] = str(request_id)
        return QueryResponse(
            answer=answer_text,
            status=outcome,
            citations=citations,
            request_id=request_id,
        )
    except IngestionFailure as error:
        await record_query(
            session,
            identity=identity,
            request_id=request_id,
            question=body.question,
            collection_ids=body.collection_ids,
            retrieved_chunk_ids=[],
            latency_ms=round((time.perf_counter() - started) * 1000),
            model_id=embedding_provider.model,
            outcome="embedding_unavailable",
        )
        logger.warning(
            "Query embedding failed",
            extra={"request_id": str(request_id), "failure_code": error.code},
        )
        return _error_response(
            request_id,
            "EMBEDDING_UNAVAILABLE",
            "Query embedding is temporarily unavailable.",
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except GenerationFailure as error:
        await record_query(
            session,
            identity=identity,
            request_id=request_id,
            question=body.question,
            collection_ids=body.collection_ids,
            retrieved_chunk_ids=[],
            latency_ms=round((time.perf_counter() - started) * 1000),
            model_id=generation_provider.model if generation_provider else None,
            outcome="generation_unavailable",
        )
        logger.warning(
            "Query generation failed",
            extra={"request_id": str(request_id), "failure_code": error.code},
        )
        return _error_response(
            request_id,
            "GENERATION_UNAVAILABLE",
            "Answer generation is temporarily unavailable.",
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except ValueError as error:
        await record_query(
            session,
            identity=identity,
            request_id=request_id,
            question=body.question,
            collection_ids=body.collection_ids,
            retrieved_chunk_ids=[],
            latency_ms=round((time.perf_counter() - started) * 1000),
            model_id=embedding_provider.model,
            outcome="query_processing_failed",
        )
        logger.warning(
            "Query processing failed",
            extra={"request_id": str(request_id), "failure_type": type(error).__name__},
        )
        return _error_response(
            request_id,
            "QUERY_PROCESSING_FAILED",
            "The query could not be processed.",
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    finally:
        if isinstance(embedding_provider, GoogleEmbeddingProvider):
            await embedding_provider.close()
        if isinstance(generation_provider, GoogleGenerationProvider):
            await generation_provider.close()
