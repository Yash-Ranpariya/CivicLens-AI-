"""Public non-sensitive aggregate platform metrics for CivicLens AI."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pymongo.database import Database

from backend.database import get_db
from backend.services.ai_service import get_predictor
from backend.services.priority_service import get_priority_service

router = APIRouter(prefix="/api/public", tags=["Public"])

CATEGORIES = (
    "road_damage",
    "garbage",
    "water_leakage",
    "street_infrastructure",
    "other",
)


@router.get("/stats")
def get_public_stats(db: Database = Depends(get_db)) -> dict[str, Any]:
    """Return aggregate, non-PII platform counts sourced live from MongoDB and active models."""
    total_complaints = 0
    pending_count = 0
    in_progress_count = 0
    resolved_count = 0
    rejected_count = 0
    total_ai_predictions = 0
    category_counts: dict[str, int] = {c: 0 for c in CATEGORIES}

    try:
        complaints_col = db["complaints"]
        total_complaints = int(complaints_col.count_documents({}))
        for row in complaints_col.aggregate(
            [{"$group": {"_id": "$status", "count": {"$sum": 1}}}]
        ):
            key = row.get("_id")
            val = int(row.get("count", 0))
            if key == "pending":
                pending_count = val
            elif key == "in_progress":
                in_progress_count = val
            elif key == "resolved":
                resolved_count = val
            elif key == "rejected":
                rejected_count = val

        for row in complaints_col.aggregate(
            [{"$group": {"_id": "$category", "count": {"$sum": 1}}}]
        ):
            cat = row.get("_id")
            if cat in category_counts:
                category_counts[cat] = int(row.get("count", 0))

        total_ai_predictions = int(db["model_predictions"].count_documents({}))
    except Exception:
        pass

    model_info = get_predictor().model_status()
    return {
        "total_complaints": total_complaints,
        "pending_count": pending_count,
        "in_progress_count": in_progress_count,
        "resolved_count": resolved_count,
        "rejected_count": rejected_count,
        "category_counts": category_counts,
        "total_ai_predictions": total_ai_predictions,
        "loaded_models": list(model_info["loaded_models"].keys()),
        "unavailable_models": model_info["unavailable_models"],
        "priority_mode": get_priority_service().mode,
    }
