"""Privacy-scoped MongoDB complaint tracking extractor for the GenAI Assistant."""

from __future__ import annotations

import re
from typing import Any

from bson import ObjectId
from pymongo import DESCENDING
from pymongo.database import Database

OBJECT_ID_RE = re.compile(r"\b[0-9a-fA-F]{24}\b")

TRACKING_KEYWORDS = (
    "status",
    "track",
    "my complaint",
    "my complaints",
    "complaint",
    "complaints",
    "pending",
    "resolved",
    "in_progress",
    "in progress",
    "update",
    "ફરિયાદ",
    "સ્થિતિ",
    "સ્ટેટસ",
    "તપાસ",
    "મારી",
    "शिकायत",
    "स्थिति",
    "स्टेटस",
    "जांच",
    "मेरी",
)


def _format_card(doc: dict[str, Any]) -> dict[str, Any]:
    loc = doc.get("location") or {}
    return {
        "id": str(doc["_id"]),
        "title": doc["title"],
        "category": doc["category"],
        "status": doc["status"],
        "priority": doc["priority"],
        "ward": loc.get("ward"),
        "city": loc.get("city", "Pune"),
        "resolution_note": doc.get("resolution_note"),
        "officially_resolved": doc["status"] == "resolved",
        "updated_at": doc["updated_at"].isoformat() if doc.get("updated_at") else None,
    }


def extract_tracking_context(
    db: Database,
    current_user: dict[str, Any],
    user_message: str,
) -> dict[str, Any]:
    """Fetch authentic complaint status records from MongoDB strictly obeying user privacy."""
    explicit_ids = OBJECT_ID_RE.findall(user_message)
    lowered = user_message.lower()
    is_admin = current_user.get("role") == "admin"

    tracked_cards: list[dict[str, Any]] = []
    privacy_blocked_ids: list[str] = []
    not_found_ids: list[str] = []

    if explicit_ids:
        for raw_id in explicit_ids[:5]:
            oid = ObjectId(raw_id)
            doc = db["complaints"].find_one({"_id": oid})
            if not doc:
                not_found_ids.append(raw_id)
                continue
            if not is_admin and doc["user_id"] != current_user["_id"]:
                privacy_blocked_ids.append(raw_id)
                continue
            tracked_cards.append(_format_card(doc))

        return {
            "triggered": True,
            "tracked_complaints": tracked_cards,
            "privacy_blocked_ids": privacy_blocked_ids,
            "not_found_ids": not_found_ids,
        }

    wants_tracking = any(kw in lowered or kw in user_message for kw in TRACKING_KEYWORDS)
    if not wants_tracking:
        return {
            "triggered": False,
            "tracked_complaints": [],
            "privacy_blocked_ids": [],
            "not_found_ids": [],
        }

    # Citizens strictly see only their own complaints; admins see recent system complaints
    query: dict[str, Any] = {} if is_admin else {"user_id": current_user["_id"]}
    cursor = db["complaints"].find(query).sort("created_at", DESCENDING).limit(5)
    tracked_cards = [_format_card(doc) for doc in cursor]

    return {
        "triggered": True,
        "tracked_complaints": tracked_cards,
        "privacy_blocked_ids": [],
        "not_found_ids": [],
    }
