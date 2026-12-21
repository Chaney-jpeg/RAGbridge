"""Resource-level collection membership policy."""

import uuid
from enum import StrEnum

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.selectable import Exists

from app.db.models import (
    ApplicationAdministrator,
    Collection,
    CollectionMembership,
    MembershipRole,
)
from app.modules.auth.identity import AuthenticatedIdentity


class CollectionPermission(StrEnum):
    READ = "read"
    CONTRIBUTE = "contribute"
    MANAGE = "manage"


_ALLOWED_ROLES: dict[CollectionPermission, tuple[MembershipRole, ...]] = {
    CollectionPermission.READ: (
        MembershipRole.VIEWER,
        MembershipRole.CONTRIBUTOR,
        MembershipRole.MANAGER,
    ),
    CollectionPermission.CONTRIBUTE: (MembershipRole.CONTRIBUTOR, MembershipRole.MANAGER),
    CollectionPermission.MANAGE: (MembershipRole.MANAGER,),
}
READ_ROLES = _ALLOWED_ROLES[CollectionPermission.READ]


async def list_accessible_collections(
    session: AsyncSession, identity: AuthenticatedIdentity
) -> list[Collection]:
    """Return assigned collections, or every collection for an explicit app administrator."""
    has_membership = (
        select(CollectionMembership.collection_id)
        .where(
            CollectionMembership.collection_id == Collection.id,
            CollectionMembership.application_id == identity.application_id,
            CollectionMembership.user_id == identity.user_id,
            CollectionMembership.role.in_(_ALLOWED_ROLES[CollectionPermission.READ]),
        )
        .exists()
    )
    is_admin = application_admin_exists(identity)
    statement = (
        select(Collection)
        .where(
            Collection.application_id == identity.application_id,
            or_(has_membership, is_admin),
        )
        .order_by(Collection.created_at, Collection.id)
    )
    result = await session.scalars(statement)
    return list(result.all())


async def get_authorized_collection(
    session: AsyncSession,
    identity: AuthenticatedIdentity,
    collection_id: uuid.UUID,
    permission: CollectionPermission = CollectionPermission.READ,
) -> Collection | None:
    """Authorize explicit collection membership or an operator-granted app administrator."""
    has_membership = (
        select(CollectionMembership.collection_id)
        .where(
            CollectionMembership.collection_id == Collection.id,
            CollectionMembership.application_id == identity.application_id,
            CollectionMembership.user_id == identity.user_id,
            CollectionMembership.role.in_(_ALLOWED_ROLES[permission]),
        )
        .exists()
    )
    statement = select(Collection).where(
        Collection.id == collection_id,
        Collection.application_id == identity.application_id,
        or_(has_membership, application_admin_exists(identity)),
    )
    return await session.scalar(statement)


def application_admin_exists(identity: AuthenticatedIdentity) -> Exists:
    """SQL predicate for an application-wide grant provisioned by a trusted operator."""
    return (
        select(ApplicationAdministrator.user_id)
        .where(
            ApplicationAdministrator.application_id == identity.application_id,
            ApplicationAdministrator.user_id == identity.user_id,
        )
        .exists()
    )


async def is_application_administrator(
    session: AsyncSession, identity: AuthenticatedIdentity
) -> bool:
    return bool(await session.scalar(select(application_admin_exists(identity))))
