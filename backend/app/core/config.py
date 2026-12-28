"""Environment-backed application settings."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables and the root .env file."""

    app_name: str = "RAGBridge API"
    environment: str = "local"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    database_url: str = "postgresql+asyncpg://ragbridge:replace-me@localhost:5432/ragbridge"
    run_ingestion_worker: bool = False
    jwt_issuer: str | None = None
    jwt_audience: str = "ragbridge"
    jwt_public_key_b64: str | None = None
    demo_enabled: bool = False
    demo_jwt_issuer: str | None = None
    demo_jwt_private_key_b64: str | None = None
    demo_jwt_public_key_b64: str | None = None
    demo_token_ttl_seconds: int = Field(default=1800, ge=300, le=3600)
    document_storage_backend: str = "local"
    document_storage_dir: str = ".local/documents"
    document_storage_bucket: str | None = None
    document_storage_region: str | None = None
    document_storage_endpoint_url: str | None = None
    document_storage_prefix: str = ""
    max_upload_bytes: int = Field(default=10 * 1024 * 1024, gt=0)
    google_api_key: str | None = None
    google_embedding_model: str = "gemini-embedding-001"
    google_embedding_version: str = "v1"
    google_generation_model: str = "gemini-2.5-flash"
    query_context_token_budget: int = Field(default=6000, gt=0)
    query_hash_secret: str | None = None
    cors_origins: str = ""

    @field_validator("database_url")
    @classmethod
    def normalize_postgres_url(cls, value: str) -> str:
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+asyncpg://", 1)
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+asyncpg://", 1)
        return value

    @model_validator(mode="after")
    def validate_storage_configuration(self) -> Settings:
        backend = self.document_storage_backend.lower()
        if backend not in {"local", "s3"}:
            raise ValueError("DOCUMENT_STORAGE_BACKEND must be 'local' or 's3'.")
        if backend == "s3" and not (self.document_storage_bucket or "").strip():
            raise ValueError("DOCUMENT_STORAGE_BUCKET is required for S3 storage.")
        if self.demo_enabled and not all(
            (self.demo_jwt_issuer, self.demo_jwt_private_key_b64, self.demo_jwt_public_key_b64)
        ):
            raise ValueError(
                "DEMO_JWT_ISSUER, DEMO_JWT_PRIVATE_KEY_B64, and "
                "DEMO_JWT_PUBLIC_KEY_B64 are required when DEMO_ENABLED is true."
            )
        return self

    model_config = SettingsConfigDict(
        env_file=REPOSITORY_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
