"""Notification Pydantic schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class NotificationResponse(BaseModel):
    id: str
    user_id: str
    complaint_id: str | None = None
    type: str
    title: str
    message: str
    is_read: bool
    created_at: datetime
