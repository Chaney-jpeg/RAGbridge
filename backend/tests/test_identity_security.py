"""Security tests for verified identity and collection isolation."""

import base64
import hashlib
import hmac
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import jwt
import pytest
import pytest_asyncio
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, generate_private_key
from sqlalchemy import event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.routes import documents as document_routes
from app.api.routes import query as query_routes
from app.core.config import settings
from app.db.base import Base
from app.db.models import (
    Application,
    ApplicationAdministrator,
    AuditEvent,
    Collection,
    CollectionMembership,
    Document,
    DocumentStatus,
    IngestionJob,
    IngestionJobStatus,
    MembershipRole,
    QueryLog,
    User,
)
from app.db.session import get_session
from app.main import app
from app.modules.auth.identity import AuthenticatedIdentity
from app.modules.auth.policy import (
    CollectionPermission,
    get_authorized_collection,
)
from app.modules.demo.fixtures import (
    DEMO_APPLICATION_ID,
    DEMO_APPLICATION_SLUG,
    DEMO_COLLECTION_ID,
    DEMO_COURSE_REFERENCE,
    DEMO_EXTERNAL_SUBJECT,
    DEMO_USER_ID,
    seed_demo_fixtures,
)
from app.modules.query.generation import EvidencePassage, ModelAnswer
from app.modules.query.retrieval import RetrievedChunk

ISSUER = "https://issuer.example.test"
AUDIENCE = "ragbridge"


@dataclass(frozen=True)
class SeedData:
    application_a: Application
    application_b: Application
    student_a: User
    student_b: User
    contributor: User
    application_admin: User
    viewer_collection: Collection
    unassigned_collection: Collection
    manager_collection: Collection
    contributor_collection: Collection
    other_application_collection: Collection


@pytest.fixture
def rsa_keys() -> tuple[RSAPrivateKey, RSAPrivateKey, str]:
    private_key = generate_private_key(public_exponent=65537, key_size=2048)
    other_private_key = generate_private_key(public_exponent=65537, key_size=2048)
    public_key_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    public_key_b64 = base64.b64encode(public_key_pem).decode("ascii")
    return private_key, other_private_key, public_key_b64


@pytest_asyncio.fixture
async def session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def enable_foreign_keys(connection: Any, _: Any) -> None:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest_asyncio.fixture
async def client(
    session_factory: async_sessionmaker[AsyncSession],
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[httpx.AsyncClient]:
    _, _, public_key_b64 = rsa_keys
    monkeypatch.setattr(settings, "jwt_issuer", ISSUER)
    monkeypatch.setattr(settings, "jwt_audience", AUDIENCE)
    monkeypatch.setattr(settings, "jwt_public_key_b64", public_key_b64)

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    previous_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_session] = override_session
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)


@pytest_asyncio.fixture
async def seed_data(session_factory: async_sessionmaker[AsyncSession]) -> SeedData:
    app_a = Application(id=uuid.uuid4(), name="Host A", slug="host-a")
    app_b = Application(id=uuid.uuid4(), name="Host B", slug="host-b")
    student_a = User(
        id=uuid.uuid4(),
        application_id=app_a.id,
        external_subject_id="student-42",
    )
    student_b = User(
        id=uuid.uuid4(),
        application_id=app_b.id,
        external_subject_id="student-42",
    )
    contributor = User(
        id=uuid.uuid4(),
        application_id=app_a.id,
        external_subject_id="lecturer-8",
    )
    application_admin = User(
        id=uuid.uuid4(),
        application_id=app_a.id,
        external_subject_id="host-admin",
    )
    viewer_collection = Collection(
        id=uuid.uuid4(),
        application_id=app_a.id,
        name="Course A",
    )
    unassigned_collection = Collection(
        id=uuid.uuid4(),
        application_id=app_a.id,
        name="Course B",
    )
    manager_collection = Collection(
        id=uuid.uuid4(),
        application_id=app_a.id,
        name="Course C",
    )
    contributor_collection = Collection(
        id=uuid.uuid4(),
        application_id=app_a.id,
        name="Course D",
    )
    other_application_collection = Collection(
        id=uuid.uuid4(),
        application_id=app_b.id,
        name="Host B Course",
    )

    async with session_factory() as session:
        session.add_all([app_a, app_b])
        await session.flush()
        session.add_all([student_a, student_b, contributor, application_admin])
        await session.flush()
        session.add(
            ApplicationAdministrator(
                application_id=app_a.id,
                user_id=application_admin.id,
            )
        )
        session.add_all(
            [
                viewer_collection,
                unassigned_collection,
                manager_collection,
                contributor_collection,
                other_application_collection,
            ]
        )
        await session.flush()
        session.add_all(
            [
                CollectionMembership(
                    application_id=app_a.id,
                    collection_id=viewer_collection.id,
                    user_id=student_a.id,
                    role=MembershipRole.VIEWER,
                ),
                CollectionMembership(
                    application_id=app_a.id,
                    collection_id=manager_collection.id,
                    user_id=student_a.id,
                    role=MembershipRole.MANAGER,
                ),
                CollectionMembership(
                    application_id=app_a.id,
                    collection_id=contributor_collection.id,
                    user_id=contributor.id,
                    role=MembershipRole.CONTRIBUTOR,
                ),
                CollectionMembership(
                    application_id=app_b.id,
                    collection_id=other_application_collection.id,
                    user_id=student_b.id,
                    role=MembershipRole.MANAGER,
                ),
            ]
        )
        await session.commit()

    return SeedData(
        application_a=app_a,
        application_b=app_b,
        student_a=student_a,
        student_b=student_b,
        contributor=contributor,
        application_admin=application_admin,
        viewer_collection=viewer_collection,
        unassigned_collection=unassigned_collection,
        manager_collection=manager_collection,
        contributor_collection=contributor_collection,
        other_application_collection=other_application_collection,
    )


def create_token(
    private_key: RSAPrivateKey,
    application_id: uuid.UUID,
    subject: str,
    claims: dict[str, Any] | None = None,
) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "sub": subject,
        "app_id": str(application_id),
        "iat": now,
        "exp": now + timedelta(minutes=5),
    }
    if claims:
        payload.update(claims)
    return jwt.encode(payload, private_key, algorithm="RS256")


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_user_sees_only_explicitly_assigned_collections(
    client: httpx.AsyncClient,
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
) -> None:
    private_key, _, _ = rsa_keys
    token = create_token(private_key, seed_data.application_a.id, "student-42")

    response = await client.get("/api/v1/collections", headers=bearer(token))

    assert response.status_code == 200
    assert {item["id"] for item in response.json()} == {
        str(seed_data.viewer_collection.id),
        str(seed_data.manager_collection.id),
    }


@pytest.mark.asyncio
async def test_cross_course_and_cross_application_access_are_hidden(
    client: httpx.AsyncClient,
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
) -> None:
    private_key, _, _ = rsa_keys
    token = create_token(
        private_key,
        seed_data.application_a.id,
        "student-42",
        {"role": "manager", "user_id": str(seed_data.student_b.id)},
    )

    cross_course = await client.get(
        f"/api/v1/collections/{seed_data.unassigned_collection.id}",
        headers=bearer(token),
    )
    cross_application = await client.get(
        f"/api/v1/collections/{seed_data.other_application_collection.id}",
        headers=bearer(token),
    )
    forged_body = await client.request(
        "GET",
        f"/api/v1/collections/{seed_data.unassigned_collection.id}",
        headers=bearer(token),
        json={"user_id": str(seed_data.student_b.id), "role": "manager"},
    )

    assert cross_course.status_code == 404
    assert cross_application.status_code == 404
    assert forged_body.status_code == 404


@pytest.mark.asyncio
async def test_same_subject_is_resolved_inside_claimed_application(
    client: httpx.AsyncClient,
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
) -> None:
    private_key, _, _ = rsa_keys
    token = create_token(private_key, seed_data.application_b.id, "student-42")

    response = await client.get("/api/v1/collections", headers=bearer(token))

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [
        str(seed_data.other_application_collection.id)
    ]


@pytest.mark.asyncio
async def test_explicit_application_admin_is_scoped_to_one_host(
    client: httpx.AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
) -> None:
    private_key, _, _ = rsa_keys
    token = create_token(private_key, seed_data.application_a.id, "host-admin")
    document_a = Document(
        id=uuid.uuid4(),
        application_id=seed_data.application_a.id,
        collection_id=seed_data.unassigned_collection.id,
        uploaded_by_user_id=seed_data.student_a.id,
        filename="course-a.pdf",
        mime_type="application/pdf",
        file_size=20,
        storage_provider="test",
        storage_key=f"{seed_data.application_a.id}/{uuid.uuid4()}.pdf",
        checksum="a" * 64,
        status=DocumentStatus.READY,
    )
    document_b = Document(
        id=uuid.uuid4(),
        application_id=seed_data.application_b.id,
        collection_id=seed_data.other_application_collection.id,
        uploaded_by_user_id=seed_data.student_b.id,
        filename="course-b.pdf",
        mime_type="application/pdf",
        file_size=20,
        storage_provider="test",
        storage_key=f"{seed_data.application_b.id}/{uuid.uuid4()}.pdf",
        checksum="b" * 64,
        status=DocumentStatus.READY,
    )
    query_a = QueryLog(
        application_id=seed_data.application_a.id,
        user_id=seed_data.application_admin.id,
        request_id=uuid.uuid4(),
        question_hash=None,
        collection_ids=[str(seed_data.unassigned_collection.id)],
        retrieved_chunk_ids=[],
        latency_ms=5,
        model_id=None,
        status="insufficient_evidence",
    )
    query_b = QueryLog(
        application_id=seed_data.application_b.id,
        user_id=seed_data.student_b.id,
        request_id=uuid.uuid4(),
        question_hash=None,
        collection_ids=[str(seed_data.other_application_collection.id)],
        retrieved_chunk_ids=[],
        latency_ms=5,
        model_id=None,
        status="answered",
    )
    audit_a = AuditEvent(
        application_id=seed_data.application_a.id,
        actor_user_id=seed_data.application_admin.id,
        action="test.action",
        resource_type="test",
        resource_id=uuid.uuid4(),
        outcome="success",
        safe_metadata={},
    )
    audit_b = AuditEvent(
        application_id=seed_data.application_b.id,
        actor_user_id=seed_data.student_b.id,
        action="test.action",
        resource_type="test",
        resource_id=uuid.uuid4(),
        outcome="success",
        safe_metadata={},
    )
    async with session_factory() as session:
        session.add_all([document_a, document_b, query_a, query_b, audit_a, audit_b])
        await session.commit()

    collections = await client.get("/api/v1/collections", headers=bearer(token))
    documents = await client.get("/api/v1/admin/documents", headers=bearer(token))
    queries = await client.get("/api/v1/admin/queries", headers=bearer(token))
    events = await client.get("/api/v1/admin/audit-events", headers=bearer(token))
    admin_status = await client.get(
        f"/api/v1/documents/{document_a.id}/status",
        headers=bearer(token),
    )
    student_token = create_token(private_key, seed_data.application_a.id, "student-42")
    hidden_status = await client.get(
        f"/api/v1/documents/{document_a.id}/status",
        headers=bearer(student_token),
    )

    assert collections.status_code == 200
    assert {item["id"] for item in collections.json()} == {
        str(seed_data.viewer_collection.id),
        str(seed_data.unassigned_collection.id),
        str(seed_data.manager_collection.id),
        str(seed_data.contributor_collection.id),
    }
    assert documents.status_code == 200
    assert [item["document_id"] for item in documents.json()] == [str(document_a.id)]
    assert queries.status_code == 200
    assert [item["request_id"] for item in queries.json()] == [str(query_a.request_id)]
    assert events.status_code == 200
    assert [item["event_id"] for item in events.json()] == [str(audit_a.id)]
    assert admin_status.status_code == 200
    assert hidden_status.status_code == 404


@pytest.mark.asyncio
async def test_admin_diagnostics_require_explicit_application_grant(
    client: httpx.AsyncClient,
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
) -> None:
    private_key, _, _ = rsa_keys
    token = create_token(private_key, seed_data.application_a.id, "student-42")

    response = await client.get("/api/v1/admin/queries", headers=bearer(token))

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_membership_foreign_keys_prevent_cross_application_links(
    session_factory: async_sessionmaker[AsyncSession],
    seed_data: SeedData,
) -> None:
    async with session_factory() as session:
        session.add(
            CollectionMembership(
                application_id=seed_data.application_a.id,
                collection_id=seed_data.other_application_collection.id,
                user_id=seed_data.student_a.id,
                role=MembershipRole.MANAGER,
            )
        )
        with pytest.raises(IntegrityError):
            await session.commit()


@pytest.mark.asyncio
async def test_collection_policy_respects_membership_role(
    session_factory: async_sessionmaker[AsyncSession],
    seed_data: SeedData,
) -> None:
    viewer = AuthenticatedIdentity(
        application_id=seed_data.application_a.id,
        user_id=seed_data.student_a.id,
        external_subject_id=seed_data.student_a.external_subject_id,
    )
    contributor = AuthenticatedIdentity(
        application_id=seed_data.application_a.id,
        user_id=seed_data.contributor.id,
        external_subject_id="lecturer-8",
    )

    async with session_factory() as session:
        assert (
            await get_authorized_collection(
                session,
                viewer,
                seed_data.viewer_collection.id,
                CollectionPermission.READ,
            )
        ) is not None
        assert (
            await get_authorized_collection(
                session,
                viewer,
                seed_data.viewer_collection.id,
                CollectionPermission.CONTRIBUTE,
            )
        ) is None
        assert (
            await get_authorized_collection(
                session,
                viewer,
                seed_data.viewer_collection.id,
                CollectionPermission.MANAGE,
            )
        ) is None
        assert (
            await get_authorized_collection(
                session,
                contributor,
                seed_data.contributor_collection.id,
                CollectionPermission.CONTRIBUTE,
            )
        ) is not None
        assert (
            await get_authorized_collection(
                session,
                contributor,
                seed_data.contributor_collection.id,
                CollectionPermission.MANAGE,
            )
        ) is None
        assert (
            await get_authorized_collection(
                session,
                viewer,
                seed_data.manager_collection.id,
                CollectionPermission.MANAGE,
            )
        ) is not None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "claims",
    [
        {"iss": "https://wrong-issuer.example.test"},
        {"aud": "wrong-audience"},
        {"exp": datetime.now(UTC) - timedelta(minutes=1)},
        {"iat": None},
        {"app_id": "not-a-uuid"},
        {"sub": ""},
    ],
)
async def test_invalid_claims_are_rejected(
    client: httpx.AsyncClient,
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
    claims: dict[str, Any],
) -> None:
    private_key, _, _ = rsa_keys
    token = create_token(private_key, seed_data.application_a.id, "student-42", claims)

    response = await client.get("/api/v1/collections", headers=bearer(token))

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_token_with_wrong_signing_key_is_rejected(
    client: httpx.AsyncClient,
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
) -> None:
    _, other_private_key, _ = rsa_keys
    token = create_token(other_private_key, seed_data.application_a.id, "student-42")

    response = await client.get("/api/v1/collections", headers=bearer(token))

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_invalid_verification_key_configuration_fails_closed(
    client: httpx.AsyncClient,
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    private_key, _, _ = rsa_keys
    monkeypatch.setattr(
        settings,
        "jwt_public_key_b64",
        base64.b64encode(b"not a PEM key").decode("ascii"),
    )
    token = create_token(private_key, seed_data.application_a.id, "student-42")

    response = await client.get("/api/v1/collections", headers=bearer(token))

    assert response.status_code == 503


@pytest.mark.asyncio
async def test_collection_endpoints_require_bearer_token(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/collections")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_document_upload_requires_contributor_membership(
    client: httpx.AsyncClient,
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
) -> None:
    private_key, _, _ = rsa_keys
    token = create_token(private_key, seed_data.application_a.id, "student-42")

    response = await client.post(
        f"/api/v1/collections/{seed_data.viewer_collection.id}/documents",
        headers=bearer(token),
        files={"file": ("course.pdf", b"%PDF-1.7\ncontent", "application/pdf")},
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_document_upload_queues_work_and_status_is_membership_scoped(
    client: httpx.AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    private_key, _, _ = rsa_keys
    contributor_token = create_token(private_key, seed_data.application_a.id, "lecturer-8")
    student_token = create_token(private_key, seed_data.application_a.id, "student-42")

    class StorageStub:
        provider_name = "test"

        async def put(self, key: str, payload: bytes) -> None:
            assert key.endswith(".pdf")
            assert payload.startswith(b"%PDF-")

        async def get(self, key: str) -> bytes:
            raise AssertionError("upload test does not run ingestion")

        async def delete(self, key: str) -> None:
            return None

    monkeypatch.setattr(document_routes, "get_document_storage", StorageStub)
    response = await client.post(
        f"/api/v1/collections/{seed_data.contributor_collection.id}/documents",
        headers=bearer(contributor_token),
        files={"file": ("course.pdf", b"%PDF-1.7\ncontent", "application/pdf")},
    )

    assert response.status_code == 202
    assert response.json()["status"] == "queued"
    document_id = response.json()["document_id"]
    status_response = await client.get(
        f"/api/v1/documents/{document_id}/status",
        headers=bearer(contributor_token),
    )
    hidden_from_other_course = await client.get(
        f"/api/v1/documents/{document_id}/status",
        headers=bearer(student_token),
    )

    assert status_response.status_code == 200
    assert status_response.json()["document_id"] == document_id
    assert hidden_from_other_course.status_code == 404
    async with session_factory() as session:
        document = await session.get(Document, uuid.UUID(document_id))
        job = await session.scalar(
            select(IngestionJob).where(IngestionJob.document_id == uuid.UUID(document_id))
        )
        assert document is not None and document.status == DocumentStatus.QUEUED
        assert job is not None and job.status == IngestionJobStatus.QUEUED


class QueryEmbeddingStub:
    model = "test-model"
    version = "test-version"

    async def embed_query(self, question: str) -> list[float]:
        return [0.0] * 768


class QueryGenerationStub:
    model = "test-generation"

    def __init__(self, answer: ModelAnswer) -> None:
        self.result = answer
        self.received: list[EvidencePassage] = []

    async def answer(self, question: str, evidence: list[EvidencePassage]) -> ModelAnswer:
        self.received = evidence
        return self.result


@pytest.mark.asyncio
@pytest.mark.parametrize("scope", ["unassigned", "other_application"])
async def test_query_hides_unassigned_and_cross_application_collections_before_retrieval(
    client: httpx.AsyncClient,
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
    monkeypatch: pytest.MonkeyPatch,
    scope: str,
) -> None:
    private_key, _, _ = rsa_keys
    token = create_token(private_key, seed_data.application_a.id, "student-42")
    collection = (
        seed_data.unassigned_collection
        if scope == "unassigned"
        else seed_data.other_application_collection
    )

    def provider_must_not_be_created() -> QueryEmbeddingStub:
        raise AssertionError("unauthorized scope must be rejected before provider use")

    monkeypatch.setattr(query_routes, "get_embedding_provider", provider_must_not_be_created)
    monkeypatch.setattr(
        query_routes,
        "retrieve_chunks",
        lambda *args, **kwargs: pytest.fail("unauthorized scope reached vector retrieval"),
    )

    response = await client.post(
        "/api/v1/query",
        headers=bearer(token),
        json={"question": "What does the course say?", "collection_ids": [str(collection.id)]},
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
    assert response.json()["error"]["request_id"]
    assert response.headers["x-request-id"] == response.json()["error"]["request_id"]


@pytest.mark.asyncio
async def test_query_returns_backend_citation_only_for_model_cited_evidence(
    client: httpx.AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    private_key, _, _ = rsa_keys
    monkeypatch.setattr(settings, "query_hash_secret", "test-hash-secret")
    token = create_token(private_key, seed_data.application_a.id, "lecturer-8")
    chunk = RetrievedChunk(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        filename="course-notes.pdf",
        text="Normalization reduces data redundancy.",
        provenance=[
            {"type": "page", "page": 4},
            {"type": "section", "title": "Normal Forms"},
        ],
        distance=0.12,
    )
    generation = QueryGenerationStub(
        ModelAnswer(
            answer="Normalization reduces duplicated data.",
            citation_ids=["c1"],
            insufficient_evidence=False,
        )
    )
    monkeypatch.setattr(query_routes, "get_embedding_provider", QueryEmbeddingStub)
    monkeypatch.setattr(query_routes, "get_generation_provider", lambda: generation)

    async def retrieve_only_authorized_collection(
        *args: Any, **kwargs: Any
    ) -> list[RetrievedChunk]:
        assert args[2] == [seed_data.contributor_collection.id]
        assert args[1].application_id == seed_data.application_a.id
        return [chunk]

    monkeypatch.setattr(query_routes, "retrieve_chunks", retrieve_only_authorized_collection)
    response = await client.post(
        "/api/v1/query",
        headers=bearer(token),
        json={
            "question": "Why normalize?",
            "collection_ids": [str(seed_data.contributor_collection.id)],
        },
    )

    assert response.status_code == 200
    assert response.headers["x-request-id"] == response.json()["request_id"]
    assert response.json()["status"] == "answered"
    assert response.json()["citations"] == [
        {
            "document_id": str(chunk.document_id),
            "filename": "course-notes.pdf",
            "chunk_id": str(chunk.chunk_id),
            "page_number": 4,
            "section_title": "Normal Forms",
            "excerpt": chunk.text,
        }
    ]
    assert generation.received == [EvidencePassage(citation_id="c1", text=chunk.text)]
    async with session_factory() as session:
        logs = list((await session.scalars(select(QueryLog))).all())
    assert len(logs) == 1
    assert logs[0].status == "answered"
    assert (
        logs[0].question_hash
        == hmac.new(
            b"test-hash-secret",
            b"Why normalize?",
            hashlib.sha256,
        ).hexdigest()
    )
    assert logs[0].retrieved_chunk_ids == [str(chunk.chunk_id)]


@pytest.mark.asyncio
async def test_query_abstains_if_model_cites_unknown_evidence(
    client: httpx.AsyncClient,
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    private_key, _, _ = rsa_keys
    token = create_token(private_key, seed_data.application_a.id, "lecturer-8")
    chunk = RetrievedChunk(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        filename="notes.docx",
        text="Evidence passage.",
        provenance=[],
        distance=0.1,
    )
    generation = QueryGenerationStub(
        ModelAnswer(
            answer="An unsupported answer.",
            citation_ids=["invented-citation"],
            insufficient_evidence=False,
        )
    )
    monkeypatch.setattr(query_routes, "get_embedding_provider", QueryEmbeddingStub)
    monkeypatch.setattr(query_routes, "get_generation_provider", lambda: generation)

    async def retrieve_evidence(*args: Any, **kwargs: Any) -> list[RetrievedChunk]:
        return [chunk]

    monkeypatch.setattr(query_routes, "retrieve_chunks", retrieve_evidence)
    response = await client.post(
        "/api/v1/query",
        headers=bearer(token),
        json={
            "question": "Question?",
            "collection_ids": [str(seed_data.contributor_collection.id)],
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "insufficient_evidence"
    assert response.json()["citations"] == []
    assert response.json()["answer"] == query_routes.ABSTENTION


@pytest.mark.asyncio
async def test_query_abstains_when_no_ready_evidence_is_retrieved(
    client: httpx.AsyncClient,
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    private_key, _, _ = rsa_keys
    token = create_token(private_key, seed_data.application_a.id, "lecturer-8")
    monkeypatch.setattr(query_routes, "get_embedding_provider", QueryEmbeddingStub)

    async def no_evidence(*args: Any, **kwargs: Any) -> list[RetrievedChunk]:
        return []

    def generation_must_not_be_created() -> QueryGenerationStub:
        raise AssertionError("generation must be skipped when retrieval returns no evidence")

    monkeypatch.setattr(query_routes, "retrieve_chunks", no_evidence)
    monkeypatch.setattr(query_routes, "get_generation_provider", generation_must_not_be_created)
    response = await client.post(
        "/api/v1/query",
        headers=bearer(token),
        json={
            "question": "What does this course cover?",
            "collection_ids": [str(seed_data.contributor_collection.id)],
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "insufficient_evidence"
    assert response.json()["citations"] == []


@pytest.mark.asyncio
async def test_query_rejects_client_supplied_identity_and_excessive_top_k(
    client: httpx.AsyncClient,
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
    seed_data: SeedData,
) -> None:
    private_key, _, _ = rsa_keys
    token = create_token(private_key, seed_data.application_a.id, "lecturer-8")
    headers = bearer(token)

    forged_identity = await client.post(
        "/api/v1/query",
        headers=headers,
        json={
            "question": "Question",
            "collection_ids": [str(seed_data.contributor_collection.id)],
            "user_id": str(seed_data.student_a.id),
            "role": "manager",
        },
    )
    excessive_top_k = await client.post(
        "/api/v1/query",
        headers=headers,
        json={
            "question": "Question",
            "collection_ids": [str(seed_data.contributor_collection.id)],
            "top_k": 11,
        },
    )

    assert forged_identity.status_code == 422
    assert excessive_top_k.status_code == 422


@pytest.mark.asyncio
async def test_demo_seed_is_idempotent_and_uses_normal_read_only_authorization(
    client: httpx.AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    rsa_keys: tuple[RSAPrivateKey, RSAPrivateKey, str],
) -> None:
    await seed_demo_fixtures(session_factory)
    await seed_demo_fixtures(session_factory)

    async with session_factory() as session:
        application = await session.get(Application, DEMO_APPLICATION_ID)
        user = await session.get(User, DEMO_USER_ID)
        collection = await session.get(Collection, DEMO_COLLECTION_ID)
        membership = await session.get(
            CollectionMembership,
            {"collection_id": DEMO_COLLECTION_ID, "user_id": DEMO_USER_ID},
        )
        admin = await session.scalar(
            select(ApplicationAdministrator).where(
                ApplicationAdministrator.application_id == DEMO_APPLICATION_ID,
                ApplicationAdministrator.user_id == DEMO_USER_ID,
            )
        )

    assert application is not None and application.slug == DEMO_APPLICATION_SLUG
    assert user is not None and user.external_subject_id == DEMO_EXTERNAL_SUBJECT
    assert collection is not None and collection.external_reference == DEMO_COURSE_REFERENCE
    assert membership is not None and membership.role == MembershipRole.VIEWER
    assert admin is None

    private_key, _, _ = rsa_keys
    token = create_token(private_key, DEMO_APPLICATION_ID, DEMO_EXTERNAL_SUBJECT)
    headers = bearer(token)
    collection_response = await client.get(
        f"/api/v1/collections/{DEMO_COLLECTION_ID}",
        headers=headers,
    )
    upload_response = await client.post(
        f"/api/v1/collections/{DEMO_COLLECTION_ID}/documents",
        headers=headers,
        files={"file": ("demo.pdf", b"%PDF-1.7\n", "application/pdf")},
    )

    assert collection_response.status_code == 200
    assert upload_response.status_code == 404


@pytest.mark.asyncio
async def test_demo_seed_does_not_overwrite_existing_membership(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    await seed_demo_fixtures(session_factory)
    async with session_factory() as session:
        membership = await session.get(
            CollectionMembership,
            {"collection_id": DEMO_COLLECTION_ID, "user_id": DEMO_USER_ID},
        )
        assert membership is not None
        membership.role = MembershipRole.MANAGER
        await session.commit()

    with pytest.raises(RuntimeError, match="conflicts with an existing grant"):
        await seed_demo_fixtures(session_factory)

    async with session_factory() as session:
        membership = await session.get(
            CollectionMembership,
            {"collection_id": DEMO_COLLECTION_ID, "user_id": DEMO_USER_ID},
        )
        assert membership is not None and membership.role == MembershipRole.MANAGER
