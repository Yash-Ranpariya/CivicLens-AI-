"""Complaint management routes with AI analysis, priority scoring, and RBAC."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import math
from pathlib import Path
from typing import Any

from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pymongo import DESCENDING
from pymongo.database import Database

from backend.config import PROJECT_ROOT, get_settings
from backend.database import get_db
from backend.schemas.complaints import (
    ComplaintCategory,
    ComplaintCreateRequest,
    ComplaintListResponse,
    ComplaintResponse,
    ComplaintStatus,
    ComplaintStatusUpdateRequest,
    LocationSchema,
    NearbyComplaintSummary,
    NearbyComplaintsResponse,
    PriorityLevel,
)
from backend.security import get_current_user, require_roles
from backend.services.ai_service import run_detection_and_persist
from backend.services.file_service import save_uploaded_image, validate_and_read_image
from backend.services.notification_service import create_notification
from backend.services.priority_service import get_priority_service

router = APIRouter(prefix="/api/complaints", tags=["Complaints"])


def _parse_object_id(raw_id: str) -> ObjectId:
    if not ObjectId.is_valid(raw_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid complaint ID format: '{raw_id}'.",
        )
    return ObjectId(raw_id)


def _serialize_complaint(doc: dict[str, Any]) -> ComplaintResponse:
    return ComplaintResponse(
        id=str(doc["_id"]),
        user_id=str(doc["user_id"]),
        title=doc["title"],
        description=doc["description"],
        category=doc["category"],
        status=doc["status"],
        priority=doc["priority"],
        priority_source=doc.get("priority_source", "rule_based_fallback"),
        priority_reasons=doc.get("priority_reasons", []),
        location=LocationSchema(**doc.get("location", {})),
        image_path=doc.get("image_path"),
        image_sha256=doc.get("image_sha256"),
        ai_prediction_id=str(doc["ai_prediction_id"]) if doc.get("ai_prediction_id") else None,
        ai_summary=doc.get("ai_summary"),
        resolution_note=doc.get("resolution_note"),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


@router.post("", response_model=ComplaintResponse, status_code=status.HTTP_201_CREATED)
def submit_complaint(
    payload: ComplaintCreateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> ComplaintResponse:
    """Submit a new civic complaint and compute initial priority."""
    priority_svc = get_priority_service()
    prio = priority_svc.predict(
        title=payload.title,
        description=payload.description,
        category=payload.category,
    )
    now = datetime.now(timezone.utc)
    doc = {
        "user_id": current_user["_id"],
        "title": payload.title.strip(),
        "description": payload.description.strip(),
        "category": payload.category,
        "status": "pending",
        "priority": prio["priority"],
        "priority_source": prio["mode"],
        "priority_reasons": prio["reasons"],
        "location": payload.location.model_dump(),
        "image_path": None,
        "ai_prediction_id": None,
        "ai_summary": None,
        "resolution_note": None,
        "created_at": now,
        "updated_at": now,
    }
    res = db["complaints"].insert_one(doc)
    doc["_id"] = res.inserted_id

    create_notification(
        db=db,
        user_id=current_user["_id"],
        complaint_id=res.inserted_id,
        notif_type="complaint_submitted",
        title="Complaint Registered",
        message=f"Your complaint '{doc['title']}' was logged with {doc['priority']} priority.",
    )
    return _serialize_complaint(doc)


@router.post("/{complaint_id}/image", response_model=ComplaintResponse)
async def upload_complaint_image(
    complaint_id: str,
    file: UploadFile = File(...),
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> ComplaintResponse:
    """Upload a verified image for a complaint, run YOLO detection, and update priority."""
    oid = _parse_object_id(complaint_id)
    complaint = db["complaints"].find_one({"_id": oid})
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found.")

    is_owner = complaint["user_id"] == current_user["_id"]
    is_admin = current_user.get("role") == "admin"
    if not (is_owner or is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the complaint owner or an admin can attach an image.",
        )

    raw_bytes, filename, _ = await validate_and_read_image(file)
    image_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    rel_path = save_uploaded_image(raw_bytes, filename)

    ai_result = run_detection_and_persist(
        db=db,
        image_bytes=raw_bytes,
        source_filename=filename,
        user_id=str(current_user["_id"]),
        complaint_id=complaint_id,
    )

    updated_category = complaint["category"]
    if updated_category == "other" and ai_result.get("detected_category"):
        updated_category = ai_result["detected_category"]

    loc = dict(complaint.get("location") or {})
    exif_gps = ai_result.get("exif_gps")
    if (
        loc.get("latitude") is None
        and loc.get("longitude") is None
        and isinstance(exif_gps, dict)
        and exif_gps.get("latitude") is not None
        and exif_gps.get("longitude") is not None
    ):
        loc["latitude"] = exif_gps["latitude"]
        loc["longitude"] = exif_gps["longitude"]

    detected_labels = [d["class_name"] for d in ai_result["detections"]]
    prio = get_priority_service().predict(
        title=complaint["title"],
        description=complaint["description"],
        category=updated_category,
        detected_labels=detected_labels,
        detection_count=ai_result["detection_count"],
        top_confidence=ai_result["top_confidence"] or 0.0,
    )

    ai_summary = {
        "detected_category": ai_result["detected_category"],
        "top_confidence": ai_result["top_confidence"],
        "detection_count": ai_result["detection_count"],
        "labels": sorted(set(detected_labels)),
        "skipped_tasks": ai_result["skipped_tasks"],
        "inference_ms": ai_result.get("inference_ms"),
    }
    now = datetime.now(timezone.utc)
    db["complaints"].update_one(
        {"_id": oid},
        {
            "$set": {
                "category": updated_category,
                "location": loc,
                "image_path": rel_path,
                "image_sha256": image_sha256,
                "ai_prediction_id": ObjectId(ai_result["prediction_id"]),
                "ai_summary": ai_summary,
                "priority": prio["priority"],
                "priority_source": prio["mode"],
                "priority_reasons": prio["reasons"],
                "updated_at": now,
            }
        },
    )

    create_notification(
        db=db,
        user_id=complaint["user_id"],
        complaint_id=oid,
        notif_type="ai_analysis_complete",
        title="Complaint Image Analyzed",
        message=(
            f"AI scan found {ai_result['detection_count']} detection(s) "
            f"(category: {ai_result['detected_category'] or 'none detected'})."
        ),
    )

    updated = db["complaints"].find_one({"_id": oid})
    return _serialize_complaint(updated)


@router.get("", response_model=ComplaintListResponse)
def list_complaints(
    category: ComplaintCategory | None = Query(default=None),
    complaint_status: ComplaintStatus | None = Query(default=None, alias="status"),
    priority: PriorityLevel | None = Query(default=None),
    mine_only: bool = Query(default=False),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> ComplaintListResponse:
    """List complaints with optional filtering by category, status, priority, and ownership."""
    query: dict[str, Any] = {}
    if category is not None:
        query["category"] = category
    if complaint_status is not None:
        query["status"] = complaint_status
    if priority is not None:
        query["priority"] = priority
    if mine_only or current_user.get("role") != "admin":
        query["user_id"] = current_user["_id"]

    total = db["complaints"].count_documents(query)
    cursor = (
        db["complaints"]
        .find(query)
        .sort("created_at", DESCENDING)
        .skip(skip)
        .limit(limit)
    )
    items = [_serialize_complaint(doc) for doc in cursor]
    return ComplaintListResponse(total=total, skip=skip, limit=limit, items=items)


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two WGS84 points."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


@router.get("/nearby", response_model=NearbyComplaintsResponse)
def list_nearby_open_complaints(
    latitude: float = Query(..., ge=-90.0, le=90.0),
    longitude: float = Query(..., ge=-180.0, le=180.0),
    category: ComplaintCategory | None = Query(default=None),
    radius_km: float = Query(default=0.35, gt=0.0, le=5.0),
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> NearbyComplaintsResponse:
    """Return anonymized counts and closest open reports near coordinates to flag duplicate hazards."""
    lat_delta = radius_km / 111.0 + 0.005
    lng_scale = max(0.2, abs(math.cos(math.radians(latitude))))
    lng_delta = radius_km / (111.0 * lng_scale) + 0.005

    cursor = db["complaints"].find(
        {
            "status": {"$in": ["pending", "in_progress"]},
            "location.latitude": {"$gte": latitude - lat_delta, "$lte": latitude + lat_delta},
            "location.longitude": {"$gte": longitude - lng_delta, "$lte": longitude + lng_delta},
        },
        {
            "_id": 1,
            "category": 1,
            "status": 1,
            "priority": 1,
            "location.ward": 1,
            "location.city": 1,
            "location.latitude": 1,
            "location.longitude": 1,
            "created_at": 1,
        },
    ).limit(200)

    matches: list[tuple[float, NearbyComplaintSummary]] = []
    same_cat_count = 0
    for doc in cursor:
        loc = doc.get("location") or {}
        dlat, dlng = loc.get("latitude"), loc.get("longitude")
        if dlat is None or dlng is None:
            continue
        dist_km = _haversine_km(latitude, longitude, float(dlat), float(dlng))
        if dist_km <= radius_km:
            if category is not None and doc.get("category") == category:
                same_cat_count += 1
            matches.append(
                (
                    dist_km,
                    NearbyComplaintSummary(
                        id=str(doc["_id"]),
                        category=doc["category"],
                        status=doc["status"],
                        priority=doc["priority"],
                        distance_m=max(1, int(round(dist_km * 1000.0))),
                        ward=loc.get("ward"),
                        city=loc.get("city") or "Pune",
                        created_at=doc["created_at"],
                    ),
                )
            )

    matches.sort(key=lambda pair: pair[0])
    return NearbyComplaintsResponse(
        radius_km=radius_km,
        nearby_open_count=len(matches),
        same_category_open_count=same_cat_count,
        items=[item for _, item in matches[:5]],
    )


@router.get("/{complaint_id}", response_model=ComplaintResponse)
def get_complaint_by_id(
    complaint_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> ComplaintResponse:
    """Fetch a single complaint by ID (owner or admin only)."""
    oid = _parse_object_id(complaint_id)
    doc = db["complaints"].find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found.")
    if doc["user_id"] != current_user["_id"] and current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you may only inspect complaints submitted by your account.",
        )
    return _serialize_complaint(doc)


@router.patch("/{complaint_id}/status", response_model=ComplaintResponse)
def update_complaint_status(
    complaint_id: str,
    payload: ComplaintStatusUpdateRequest,
    admin_user: dict[str, Any] = Depends(require_roles("admin")),
    db: Database = Depends(get_db),
) -> ComplaintResponse:
    """Update complaint status and notify the reporting citizen (Admin only)."""
    oid = _parse_object_id(complaint_id)
    doc = db["complaints"].find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found.")

    now = datetime.now(timezone.utc)
    db["complaints"].update_one(
        {"_id": oid},
        {
            "$set": {
                "status": payload.status,
                "resolution_note": payload.resolution_note,
                "updated_by": admin_user["_id"],
                "updated_at": now,
            }
        },
    )
    create_notification(
        db=db,
        user_id=doc["user_id"],
        complaint_id=oid,
        notif_type="status_updated",
        title="Complaint Status Updated",
        message=f"Complaint '{doc['title']}' status changed to '{payload.status}'.",
    )
    updated = db["complaints"].find_one({"_id": oid})
    return _serialize_complaint(updated)


@router.delete("/{complaint_id}")
def delete_complaint(
    complaint_id: str,
    admin_user: dict[str, Any] = Depends(require_roles("admin")),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    """Delete a complaint and clean up linked notifications, predictions, and uploaded evidence (Admin only)."""
    oid = _parse_object_id(complaint_id)
    doc = db["complaints"].find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found.")

    db["complaints"].delete_one({"_id": oid})
    db["notifications"].delete_many({"complaint_id": oid})
    db["model_predictions"].delete_many({"complaint_id": oid})

    rel_img = doc.get("image_path")
    if rel_img:
        settings = get_settings()
        cand = Path(rel_img)
        if not cand.is_absolute():
            cand = PROJECT_ROOT / cand
        resolved = cand.resolve()
        allowed_roots = [settings.upload_dir.resolve(), (PROJECT_ROOT / "uploads").resolve()]
        if resolved.exists() and any(root in resolved.parents for root in allowed_roots):
            resolved.unlink(missing_ok=True)

    return {"deleted": True, "id": complaint_id}
