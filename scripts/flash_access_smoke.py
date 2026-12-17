"""Create isolated test accounts and exercise PostgreSQL flash permissions. No USB access."""

import json
import os
import uuid
from pathlib import Path
import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from h2t.models import PlatformRole

accounts = {}
for name in ("admin", "granted", "blocked"):
    account = {
        "email": f"flash-{name}-{uuid.uuid4().hex[:10]}@example.test",
        "password": uuid.uuid4().hex,
        "name": f"Flash test {name}",
    }
    account["confirm_password"] = account["password"]
    with httpx.Client(base_url="http://localhost:8000/api/v1", timeout=20) as client:
        response = client.post("/auth/register", json=account)
        assert response.status_code == 201, response.text
        account.update(response.json())
    accounts[name] = account
with Session(create_engine(os.environ["MIGRATION_DATABASE_URL"])) as db, db.begin():
    db.add(PlatformRole(user_id=accounts["admin"]["user_id"], role="SUPER_ADMIN"))
with (
    httpx.Client(base_url="http://localhost:8000/api/v1", timeout=20) as admin,
    httpx.Client(base_url="http://localhost:8000/api/v1", timeout=20) as user,
):
    for client, name in ((admin, "admin"), (user, "granted")):
        response = client.post(
            "/auth/login", json={k: accounts[name][k] for k in ("email", "password")}
        )
        assert response.status_code == 200, response.text
    assert user.get("/firmware/manifest").status_code == 403
    target = accounts["granted"]["user_id"]
    assert (
        admin.put(
            f"/platform/users/{target}/flash-access", json={"enabled": True}
        ).status_code
        == 200
    )
    manifest = user.get("/firmware/manifest")
    assert manifest.status_code == 200, manifest.text
    data = manifest.json()
    assert user.get(data["files"][0]["url"].removeprefix("/api/v1")).status_code == 200
    assert (
        user.post(
            "/firmware/authorize", json={"release_id": data["release_id"]}
        ).status_code
        == 200
    )
    assert (
        admin.put(
            f"/platform/users/{target}/flash-access", json={"enabled": False}
        ).status_code
        == 200
    )
    assert user.get("/firmware/manifest").status_code == 403
    assert user.get(data["files"][0]["url"].removeprefix("/api/v1")).status_code == 403
    assert (
        user.post(
            "/firmware/authorize", json={"release_id": data["release_id"]}
        ).status_code
        == 403
    )
    assert (
        admin.put(
            f"/platform/users/{target}/flash-access", json={"enabled": True}
        ).status_code
        == 200
    )
    # Runtime API role cannot self-enable an account by direct SQL either.
    from h2t.db import engine

    failed = False
    try:
        with engine.begin() as connection:
            connection.execute(text("UPDATE flash_access_grants SET enabled=true"))
    except Exception:
        failed = True
    assert failed, "API role can write grants directly"
path = Path("/tmp/h2t-flash-e2e.json")
path.write_text(json.dumps(accounts))
path.chmod(0o600)
print(
    "Flash permissions verified on PostgreSQL: default deny, admin grant/revoke, private assets, authorization recheck and read-only API database privileges."
)
