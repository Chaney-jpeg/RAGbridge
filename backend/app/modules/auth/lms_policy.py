"""Reference mapping from trusted host roles to scoped RAGBridge permissions."""

from dataclasses import dataclass
from enum import StrEnum

from app.db.models import MembershipRole


class HostRole(StrEnum):
    STUDENT = "student"
    LECTURER = "lecturer"
    ADMINISTRATOR = "administrator"
    VIEWER = "viewer"


@dataclass(frozen=True, slots=True)
class HostRolePolicy:
    collection_role: MembershipRole | None
    application_admin: bool


def map_host_role(
    role: HostRole,
    *,
    collection_assignment_verified: bool,
    application_admin_provisioned: bool = False,
) -> HostRolePolicy:
    """Map a trusted LMS role only when its resource assignment is also verified."""
    if role is HostRole.ADMINISTRATOR and application_admin_provisioned:
        return HostRolePolicy(collection_role=None, application_admin=True)
    if not collection_assignment_verified:
        return HostRolePolicy(collection_role=None, application_admin=False)

    role_mapping = {
        HostRole.STUDENT: MembershipRole.VIEWER,
        HostRole.LECTURER: MembershipRole.MANAGER,
        HostRole.VIEWER: MembershipRole.VIEWER,
        HostRole.ADMINISTRATOR: MembershipRole.MANAGER,
    }
    return HostRolePolicy(
        collection_role=role_mapping[role],
        application_admin=False,
    )
