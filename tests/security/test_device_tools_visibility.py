import time
import pytest
from sqlalchemy import select
from h2t.db import transaction
from h2t.models import FlashAccessGrant, Member, PlatformRole, User


@pytest.mark.parametrize(
    "role,allowed",
    [("OWNER", True), ("ADMIN", True), ("OPERATOR", False), ("VIEWER", False)],
)
def test_setup_capability_uses_authenticated_memberships(accounts, role, allowed):
    alice, tenant = accounts[0]
    bob, _ = accounts[1]
    with transaction() as db:
        member = db.scalar(select(Member).where(Member.tenant_id == tenant))
        member.role = role
    # Bob's OWNER membership never confers rights on Alice, even with his header.
    assert (
        alice.get("/api/v1/auth/me", headers={"X-Tenant-ID": accounts[1][1]}).json()[
            "can_configure_devices"
        ]
        is allowed
    )
    assert bob.get("/api/v1/auth/me").json()["can_configure_devices"] is True
    assert alice.get("/api/v1/firmware/studio/access").status_code == 403


def test_flash_grant_is_separate_from_setup_and_platform_admin(accounts):
    alice, tenant = accounts[0]
    with transaction() as db:
        user = db.scalar(select(User).where(User.email == "alice@example.test"))
        user_id = user.id
        db.get(Member, (tenant, user_id)).role = "VIEWER"
        db.add(
            FlashAccessGrant(
                user_id=user_id,
                enabled=True,
                granted_by=user_id,
                updated_at=time.time(),
            )
        )
    assert alice.get("/api/v1/auth/me").json()["can_configure_devices"] is False
    assert alice.get("/api/v1/firmware/access").json() == {
        "allowed": True,
        "can_manage": False,
    }
    assert alice.get("/api/v1/firmware/studio/access").status_code == 403
    with transaction() as db:
        db.add(PlatformRole(user_id=user_id, role="PLATFORM_ADMIN"))
    assert alice.get("/api/v1/auth/me").json()["can_configure_devices"] is True
    assert alice.get("/api/v1/firmware/access").json()["can_manage"] is True
