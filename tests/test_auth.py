"""Authentication and RBAC endpoint tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import register_and_login


def test_register_citizen_and_duplicate_rejected(client: TestClient, db_handle) -> None:
    data = register_and_login(client, "citizen1@civiclens.in", full_name="Aarav Joshi")
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "citizen1@civiclens.in"
    assert data["user"]["role"] == "citizen"
    assert "password_hash" not in data["user"]

    # Password must be hashed in MongoDB
    stored = db_handle["users"].find_one({"email": "citizen1@civiclens.in"})
    assert stored is not None
    assert stored["password_hash"] != "StrongPass123!"
    assert stored["password_hash"].startswith("$2")

    # Duplicate email must return 409
    dup = client.post(
        "/api/auth/register",
        json={
            "email": "citizen1@civiclens.in",
            "full_name": "Duplicate",
            "password": "StrongPass123!",
        },
    )
    assert dup.status_code == 409


def test_admin_registration_requires_invite_code(client: TestClient) -> None:
    bad = client.post(
        "/api/auth/register",
        json={
            "email": "rogue@civiclens.in",
            "full_name": "Rogue Admin",
            "password": "StrongPass123!",
            "role": "admin",
        },
    )
    assert bad.status_code == 403

    good = register_and_login(
        client,
        "admin@civiclens.in",
        full_name="PMC Admin",
        role="admin",
        admin_invite_code="pytest-admin-invite-code",
    )
    assert good["user"]["role"] == "admin"


def test_login_and_me_endpoint(client: TestClient) -> None:
    register_and_login(client, "user2@civiclens.in", password="MyPassword99!")

    wrong = client.post(
        "/api/auth/login",
        json={"email": "user2@civiclens.in", "password": "WrongPassword"},
    )
    assert wrong.status_code == 401

    ok = client.post(
        "/api/auth/login",
        json={"email": "user2@civiclens.in", "password": "MyPassword99!"},
    )
    assert ok.status_code == 200
    token = ok.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "user2@civiclens.in"

    unauth = client.get("/api/auth/me")
    assert unauth.status_code == 401
