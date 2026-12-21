from app.db.models import MembershipRole
from app.modules.auth.lms_policy import HostRole, map_host_role


def test_student_and_lecturer_require_verified_collection_assignment() -> None:
    student = map_host_role(HostRole.STUDENT, collection_assignment_verified=True)
    lecturer = map_host_role(HostRole.LECTURER, collection_assignment_verified=True)
    unassigned_lecturer = map_host_role(
        HostRole.LECTURER,
        collection_assignment_verified=False,
    )

    assert student.collection_role is MembershipRole.VIEWER
    assert lecturer.collection_role is MembershipRole.MANAGER
    assert unassigned_lecturer.collection_role is None
    assert not unassigned_lecturer.application_admin


def test_application_administrator_requires_explicit_provisioning() -> None:
    unprovisioned = map_host_role(
        HostRole.ADMINISTRATOR,
        collection_assignment_verified=False,
    )
    provisioned = map_host_role(
        HostRole.ADMINISTRATOR,
        collection_assignment_verified=False,
        application_admin_provisioned=True,
    )

    assert unprovisioned.collection_role is None
    assert not unprovisioned.application_admin
    assert provisioned.collection_role is None
    assert provisioned.application_admin


def test_viewer_role_is_limited_to_an_explicitly_shared_collection() -> None:
    shared = map_host_role(HostRole.VIEWER, collection_assignment_verified=True)
    unshared = map_host_role(HostRole.VIEWER, collection_assignment_verified=False)

    assert shared.collection_role is MembershipRole.VIEWER
    assert unshared.collection_role is None
