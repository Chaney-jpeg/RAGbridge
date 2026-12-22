"""Stable, opt-in demo identity and read-only course fixture."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import (
    Application,
    ApplicationStatus,
    Collection,
    CollectionMembership,
    MembershipRole,
    User,
)
from app.db.session import SessionFactory

DEMO_APPLICATION_ID = uuid.UUID("10000000-0000-4000-8000-000000000001")
DEMO_USER_ID = uuid.UUID("10000000-0000-4000-8000-000000000002")
DEMO_COLLECTION_ID = uuid.UUID("10000000-0000-4000-8000-000000000003")

DEMO_APPLICATION_SLUG = "ragbridge-demo"
DEMO_EXTERNAL_SUBJECT = "ragbridge-demo-student"
DEMO_COURSE_REFERENCE = "ragbridge-demo-course"


async def _ensure_application(session: AsyncSession) -> Application:
    application = await session.get(Application, DEMO_APPLICATION_ID)
    slug_owner = await session.scalar(
        select(Application).where(Application.slug == DEMO_APPLICATION_SLUG)
    )
    if application is None:
        if slug_owner is not None:
            raise RuntimeError("Demo application slug is already assigned to another record.")
        application = Application(
            id=DEMO_APPLICATION_ID,
            name="RAGBridge Demo",
            slug=DEMO_APPLICATION_SLUG,
            status=ApplicationStatus.ACTIVE,
        )
        session.add(application)
        await session.flush()
    elif (
        application.slug != DEMO_APPLICATION_SLUG
        or application.status != ApplicationStatus.ACTIVE
        or (slug_owner is not None and slug_owner.id != DEMO_APPLICATION_ID)
    ):
        raise RuntimeError("Demo application fixture conflicts with an existing record.")
    return application


async def _ensure_user(session: AsyncSession, application_id: uuid.UUID) -> User:
    user = await session.get(User, DEMO_USER_ID)
    subject_owner = await session.scalar(
        select(User).where(
            User.application_id == application_id,
            User.external_subject_id == DEMO_EXTERNAL_SUBJECT,
        )
    )
    if user is None:
        if subject_owner is not None:
            raise RuntimeError("Demo subject is already assigned to another user record.")
        user = User(
            id=DEMO_USER_ID,
            application_id=application_id,
            external_subject_id=DEMO_EXTERNAL_SUBJECT,
            display_name="Demo Student",
        )
        session.add(user)
        await session.flush()
    elif (
        user.application_id != application_id
        or user.external_subject_id != DEMO_EXTERNAL_SUBJECT
        or (subject_owner is not None and subject_owner.id != DEMO_USER_ID)
    ):
        raise RuntimeError("Demo user fixture conflicts with an existing record.")
    return user


async def _ensure_collection(session: AsyncSession, application_id: uuid.UUID) -> Collection:
    collection = await session.get(Collection, DEMO_COLLECTION_ID)
    reference_owner = await session.scalar(
        select(Collection).where(
            Collection.application_id == application_id,
            Collection.external_reference == DEMO_COURSE_REFERENCE,
        )
    )
    if collection is None:
        if reference_owner is not None:
            raise RuntimeError("Demo course reference is already assigned to another collection.")
        collection = Collection(
            id=DEMO_COLLECTION_ID,
            application_id=application_id,
            name="RAGBridge Demo Course",
            description="Public-safe sample course for the demo viewer.",
            external_reference=DEMO_COURSE_REFERENCE,
        )
        session.add(collection)
        await session.flush()
    elif (
        collection.application_id != application_id
        or collection.external_reference != DEMO_COURSE_REFERENCE
        or (reference_owner is not None and reference_owner.id != DEMO_COLLECTION_ID)
    ):
        raise RuntimeError("Demo course fixture conflicts with an existing record.")
    return collection


async def _ensure_viewer_membership(session: AsyncSession, application_id: uuid.UUID) -> None:
    membership = await session.get(
        CollectionMembership,
        {"collection_id": DEMO_COLLECTION_ID, "user_id": DEMO_USER_ID},
    )
    if membership is None:
        session.add(
            CollectionMembership(
                application_id=application_id,
                collection_id=DEMO_COLLECTION_ID,
                user_id=DEMO_USER_ID,
                role=MembershipRole.VIEWER,
            )
        )
        return
    if membership.application_id != application_id or membership.role != MembershipRole.VIEWER:
        raise RuntimeError("Demo membership fixture conflicts with an existing grant.")


async def seed_demo_fixtures(
    session_factory: async_sessionmaker[AsyncSession] = SessionFactory,
) -> None:
    """Create fixed demo records only when the operator explicitly enables the fixture."""
    async with session_factory.begin() as session:
        application = await _ensure_application(session)
        await _ensure_user(session, application.id)
        await _ensure_collection(session, application.id)
        await _ensure_viewer_membership(session, application.id)
