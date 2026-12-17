import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from h2t.main import app
from h2t.db import transaction
from h2t.models import FlashAccessGrant, User
from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[2]
CATALOG = json.loads((ROOT / "firmware/boards.json").read_text())


@pytest.fixture
def permitted(accounts):
    client = accounts[0][0]
    with transaction() as db:
        user = db.scalar(select(User).where(User.email == "alice@example.test"))
        db.add(
            FlashAccessGrant(
                user_id=user.id, granted_by=user.id, enabled=True, updated_at=0
            )
        )
    return client


def test_all_board_assets_require_permission(accounts):
    anonymous = TestClient(app)
    for client, expected in ((anonymous, 401), (accounts[0][0], 403)):
        assert client.get("/api/v1/firmware/boards").status_code == expected
        for board in CATALOG:
            assert (
                client.get(
                    "/api/v1/firmware/manifest", params={"board_id": board["id"]}
                ).status_code
                == expected
            )
            root = ROOT / "firmware/releases" / board["release_directory"]
            manifest = json.loads((root / "manifest.json").read_text())
            assert client.get(manifest["files"][0]["url"]).status_code == expected


def test_catalog_manifest_assets_and_authorize_bound_to_board(permitted):
    response = permitted.get("/api/v1/firmware/boards")
    assert response.status_code == 200
    assert "no-store" in response.headers["cache-control"]
    assert len(response.json()) == 4 and all(b["available"] for b in response.json())
    releases = []
    for board in CATALOG:
        r = permitted.get("/api/v1/firmware/manifest", params={"board_id": board["id"]})
        assert r.status_code == 200
        manifest = r.json()
        releases.append(manifest["release_id"])
        assert manifest["pins"] == board["pins"]
        assert manifest["chip"] == board["chip"]
        for file in manifest["files"]:
            image = permitted.get(file["url"])
            assert image.status_code == 200 and len(image.content) == file["size"]
            assert "private" in image.headers["cache-control"]
        assert (
            permitted.post(
                "/api/v1/firmware/authorize",
                json={"release_id": manifest["release_id"], "board_id": board["id"]},
            ).status_code
            == 200
        )
    assert len(set(releases)) == 4
    assert (
        permitted.post(
            "/api/v1/firmware/authorize",
            json={"release_id": releases[0], "board_id": CATALOG[1]["id"]},
        ).status_code
        == 409
    )
    assert (
        permitted.get(
            f"/api/v1/firmware/boards/{CATALOG[1]['id']}/files/{releases[0]}/firmware.bin"
        ).status_code
        == 404
    )
    assert (
        permitted.get(
            "/api/v1/firmware/manifest", params={"board_id": "../secret"}
        ).status_code
        == 404
    )
    assert (
        permitted.get(
            f"/api/v1/firmware/boards/{CATALOG[1]['id']}/files/{releases[1]}/secret.txt"
        ).status_code
        == 404
    )
