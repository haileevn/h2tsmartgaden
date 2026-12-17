import os
import time
from sqlalchemy import select
from h2t.db import transaction
from h2t.models import PlatformRole, User, Device
from h2t import saas


def test_platform_plan_assignment_and_expiry_do_not_lock_device(
    garden, accounts, monkeypatch
):
    # SQLite uses the same test DB; PostgreSQL role/ACL is verified separately by Docker smoke.
    monkeypatch.setenv("PLATFORM_DATABASE_URL", os.environ["DATABASE_URL"])
    saas.admin_engine = None
    a, tenant, *_ = garden
    with transaction() as db:
        user = db.scalar(select(User).where(User.email == "alice@example.test"))
        db.add(PlatformRole(user_id=user.id, role="SUPER_ADMIN"))
    assert a.get("/api/v1/platform/health").status_code == 200
    plan = a.post(
        "/api/v1/platform/plans",
        json={
            "name": "PERSONAL",
            "device_quota": 1,
            "house_quota": 1,
            "member_quota": 2,
            "retention_days": 30,
        },
    )
    assert plan.status_code == 201, plan.text
    result = a.post(
        "/api/v1/platform/subscriptions",
        json={
            "tenant_id": tenant,
            "plan_id": plan.json()["id"],
            "expires": time.time() - 1,
            "status": "EXPIRED",
            "reason": "Test subscription expiry",
        },
    )
    assert result.status_code == 200, result.text
    assert a.post("/api/v1/houses", json={"name": "blocked"}).status_code == 409
    with transaction() as db:
        device = db.get(Device, garden[5]["id"])
        assert not device.locked and device.mode == "SEMI_AUTO"
    assert (
        a.post(f"/api/v1/devices/{garden[5]['id']}/emergency-stop", json={}).status_code
        == 200
    )
    saas.admin_engine.dispose()
    saas.admin_engine = None
