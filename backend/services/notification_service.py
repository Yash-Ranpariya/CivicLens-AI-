"""Notification persistence helpers for MongoDB notifications collection."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pymongo.database import Database


def create_notification(
    db: Database,
    user_id: ObjectId,
    notif_type: str,
    title: str,
    message: str,
    complaint_id: ObjectId | None = None,
) -> dict[str, Any]:
    """Insert a user notification document and return it."""
    doc = {
        "user_id": user_id,
        "complaint_id": complaint_id,
        "type": notif_type,
        "title": title,
        "message": message,
        "is_read": False,
        "created_at": datetime.now(timezone.utc),
    }
    res = db["notifications"].insert_one(doc)
    doc["_id"] = res.inserted_id
    return doc
