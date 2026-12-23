"""Shared pytest fixtures for CivicLens AI backend tests."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Generator

import mongomock
import pytest
from fastapi.testclient import TestClient

# Configure ephemeral test settings BEFORE importing backend modules
os.environ["ENVIRONMENT"] = "test"
os.environ["JWT_SECRET_KEY"] = "pytest-ephemeral-jwt-secret-key-at-least-32-bytes"
os.environ["ADMIN_INVITE_CODE"] = "pytest-admin-invite-code"
os.environ["MONGO_DB_NAME"] = "civiclens_ai_test"

from backend.config import PROJECT_ROOT, get_settings  # noqa: E402
from backend.database import ensure_indexes, set_mongo_client_for_tests  # noqa: E402
from backend.main import create_app  # noqa: E402
from backend.services.ai_service import set_predictor_for_tests  # noqa: E402


@pytest.fixture()
def client(tmp_path: Path) -> Generator[TestClient, None, None]:
    """Yield a FastAPI TestClient backed by an isolated mongomock database and temp upload dir."""
    get_settings.cache_clear()
    settings = get_settings()
    object.__setattr__(settings, "upload_dir", tmp_path / "uploads")

    mock_client = mongomock.MongoClient()
    set_mongo_client_for_tests(mock_client)
    set_predictor_for_tests(None)
    ensure_indexes(mock_client[settings.mongo_db_name])

    app = create_app()
    with TestClient(app) as tc:
        yield tc

    set_predictor_for_tests(None)
    set_mongo_client_for_tests(None)
    get_settings.cache_clear()


@pytest.fixture()
def db_handle():
    """Return active test database handle."""
    from backend.database import get_database

    return get_database()


def register_and_login(
    client: TestClient,
    email: str,
    password: str = "StrongPass123!",
    full_name: str = "Test User",
    role: str = "citizen",
    admin_invite_code: str | None = None,
) -> dict:
    payload = {
        "email": email,
        "full_name": full_name,
        "password": password,
        "role": role,
    }
    if admin_invite_code is not None:
        payload["admin_invite_code"] = admin_invite_code
    resp = client.post("/api/auth/register", json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.fixture()
def sample_pothole_image() -> Path:
    path = (
        PROJECT_ROOT
        / "data"
        / "processed"
        / "road_damage"
        / "test"
        / "images"
        / "India_India_000027.jpg"
    )
    assert path.exists(), f"Sample test image missing: {path}"
    return path


@pytest.fixture()
def sample_water_image() -> Path:
    path = (
        PROJECT_ROOT
        / "data"
        / "processed"
        / "water_leakage"
        / "test"
        / "images"
        / "test_11_mp4-0_jpg.rf.f845f2fd7eef3dc45649af26a5984e56.jpg"
    )
    assert path.exists(), f"Sample water image missing: {path}"
    return path
