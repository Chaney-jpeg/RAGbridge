"""Replaceable embedding provider boundary and Google Gemini implementation."""

from collections.abc import Sequence
from typing import Protocol

from google import genai
from google.genai import types

from app.core.config import settings
from app.db.models import EMBEDDING_DIMENSIONS
from app.modules.ingestion.content import IngestionFailure


class EmbeddingProvider(Protocol):
    model: str
    version: str

    async def embed(self, texts: Sequence[str]) -> list[list[float]]: ...

    async def embed_query(self, query: str) -> list[float]: ...


class GoogleEmbeddingProvider:
    def __init__(self) -> None:
        self.model = settings.google_embedding_model
        self.version = settings.google_embedding_version
        self.client: genai.Client | None = None

    async def _embed(self, contents: Sequence[str], *, task_type: str) -> list[list[float]]:
        if self.client is None:
            if not settings.google_api_key:
                raise IngestionFailure("embedding_provider_not_configured")
            self.client = genai.Client(api_key=settings.google_api_key)
        try:
            response = await self.client.aio.models.embed_content(
                model=self.model,
                contents=list(contents),
                config=types.EmbedContentConfig(
                    output_dimensionality=EMBEDDING_DIMENSIONS,
                    task_type=task_type,
                ),
            )
        except Exception as error:
            raise IngestionFailure("embedding_provider_unavailable", retryable=True) from error

        if response.embeddings is None or len(response.embeddings) != len(contents):
            raise IngestionFailure("embedding_response_invalid")
        embeddings: list[list[float]] = []
        for result in response.embeddings:
            if (
                result is None
                or result.values is None
                or len(result.values) != EMBEDDING_DIMENSIONS
            ):
                raise IngestionFailure("embedding_response_invalid")
            embeddings.append([float(value) for value in result.values])
        return embeddings

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return await self._embed(texts, task_type="RETRIEVAL_DOCUMENT")

    async def embed_query(self, query: str) -> list[float]:
        embeddings = await self._embed([query], task_type="RETRIEVAL_QUERY")
        return embeddings[0]

    async def close(self) -> None:
        if self.client is not None:
            await self.client.aio.aclose()
            self.client = None


def get_embedding_provider() -> EmbeddingProvider:
    return GoogleEmbeddingProvider()
