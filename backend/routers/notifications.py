"""User notification routes."""

from __future__ import annotations

from typing import Any

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import DESCENDING
from pymongo.database import Database

from backend.database import get_db
from backend.schemas.notifications import NotificationResponse
from backend.security import get_current_user

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


def _serialize_notification(doc: dict[str, Any]) -> NotificationResponse:
    return NotificationResponse(
        id=str(doc["_id"]),
        user_id=str(doc["user_id"]),
        complaint_id=str(doc["complaint_id"]) if doc.get("complaint_id") else None,
        type=doc["type"],
        title=doc["title"],
        message=doc["message"],
        is_read=bool(doc.get("is_read", False)),
        created_at=doc["created_at"],
    )


@router.get("", response_model=list[NotificationResponse])
def list_my_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> list[NotificationResponse]:
    """Return notifications belonging to the authenticated user."""
    query: dict[str, Any] = {"user_id": current_user["_id"]}
    if unread_only:
        query["is_read"] = False
    docs = (
        db["notifications"]
        .find(query)
        .sort("created_at", DESCENDING)
        .limit(limit)
    )
    return [_serialize_notification(d) for d in docs]


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
def mark_notification_read(
    notification_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> NotificationResponse:
    """Mark a notification as read."""
    if not ObjectId.is_valid(notification_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid notification ID.",
        )
    oid = ObjectId(notification_id)
    doc = db["notifications"].find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    if doc["user_id"] != current_user["_id"] and current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot modify another user's notification.",
        )
    db["notifications"].update_one({"_id": oid}, {"$set": {"is_read": True}})
    updated = db["notifications"].find_one({"_id": oid})
    return _serialize_notification(updated)
