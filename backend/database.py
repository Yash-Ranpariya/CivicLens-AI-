"""MongoDB connection manager and collection index initialization."""

from __future__ import annotations

from typing import Generator

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database

from backend.config import get_settings

_client: MongoClient | None = None


def get_mongo_client() -> MongoClient:
    """Return singleton PyMongo client."""
    global _client
    if _client is None:
        settings = get_settings()
        _client = MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=5000)
    return _client


def set_mongo_client_for_tests(client: MongoClient | None) -> None:
    """Allow test fixtures to inject an isolated client (e.g. mongomock)."""
    global _client
    _client = client


def get_database() -> Database:
    """Return configured MongoDB database instance."""
    settings = get_settings()
    return get_mongo_client()[settings.mongo_db_name]


def get_db() -> Generator[Database, None, None]:
    """FastAPI dependency yielding the active database."""
    yield get_database()


def ensure_indexes(db: Database | None = None) -> None:
    """Create indexes across users, complaints, notifications, and model_predictions."""
    target_db = db if db is not None else get_database()

    target_db["users"].create_index([("email", ASCENDING)], unique=True)
    target_db["users"].create_index([("role", ASCENDING)])

    target_db["complaints"].create_index([("user_id", ASCENDING)])
    target_db["complaints"].create_index([("category", ASCENDING), ("status", ASCENDING)])
    target_db["complaints"].create_index([("priority", ASCENDING), ("created_at", DESCENDING)])
    target_db["complaints"].create_index([("image_sha256", ASCENDING)])
    target_db["complaints"].create_index([("location.latitude", ASCENDING), ("location.longitude", ASCENDING)])

    target_db["notifications"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    target_db["notifications"].create_index([("complaint_id", ASCENDING)])

    target_db["model_predictions"].create_index([("complaint_id", ASCENDING)])
    target_db["model_predictions"].create_index([("created_at", DESCENDING)])

    target_db["genai_messages"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
