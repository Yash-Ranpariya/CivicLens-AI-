"""AI image detection and priority prediction routes."""

from __future__ import annotations

from typing import Any

from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pymongo.database import Database

from backend.database import get_db
from backend.schemas.ai import (
    AIDetectResponse,
    AIModelsStatusResponse,
    PriorityPredictRequest,
    PriorityPredictResponse,
)
from backend.security import get_current_user, rate_limit
from backend.services.ai_service import get_predictor, run_detection_and_persist
from backend.services.file_service import validate_and_read_image
from backend.services.priority_service import get_priority_service

router = APIRouter(prefix="/api/ai", tags=["AI Detection & Priority"])


@router.get("/models", response_model=AIModelsStatusResponse)
def list_ai_models(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> AIModelsStatusResponse:
    """Return loaded vs unavailable YOLO detection models."""
    status_info = get_predictor().model_status()
    return AIModelsStatusResponse(**status_info)


@router.post("/detect", response_model=AIDetectResponse)
async def detect_civic_issues(
    file: UploadFile = File(...),
    tasks: str | None = Query(
        default=None,
        description="Optional comma-separated tasks (e.g. 'pothole,garbage,water_leakage'). Defaults to all.",
    ),
    conf: float | None = Query(default=None, ge=0.05, le=0.95),
    complaint_id: str | None = Query(default=None),
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
    _: None = Depends(rate_limit("ai_detect", max_requests=30, window_seconds=60)),
) -> AIDetectResponse:
    """Run available trained YOLO models on an uploaded image and log the prediction."""
    raw_bytes, filename, _ = await validate_and_read_image(file)
    task_list = [t.strip() for t in tasks.split(",") if t.strip()] if tasks else None
    result = run_detection_and_persist(
        db=db,
        image_bytes=raw_bytes,
        source_filename=filename,
        tasks=task_list,
        conf=conf,
        user_id=str(current_user["_id"]),
        complaint_id=complaint_id,
    )
    return AIDetectResponse(**result)


@router.get("/predictions/{prediction_id}", response_model=AIDetectResponse)
def get_prediction_by_id(
    prediction_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> AIDetectResponse:
    """Return a persisted AI prediction record including bounding boxes."""
    if not ObjectId.is_valid(prediction_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid prediction ID format: '{prediction_id}'.",
        )
    doc = db["model_predictions"].find_one({"_id": ObjectId(prediction_id)})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prediction record not found.")
    if current_user.get("role") != "admin" and doc.get("user_id") != current_user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: prediction belongs to another account.",
        )
    return AIDetectResponse(
        ok=True,
        prediction_id=str(doc["_id"]),
        image_size=doc.get("image_size"),
        detected_category=doc.get("detected_category"),
        top_confidence=doc.get("top_confidence"),
        detection_count=int(doc.get("detection_count", 0)),
        detections=doc.get("detections", []),
        available_models=doc.get("available_models", []),
        skipped_tasks=doc.get("skipped_tasks", {}),
        needs_human_confirmation=bool(doc.get("needs_human_confirmation", False)),
        confirmation_reason=doc.get("confirmation_reason"),
        inference_ms=doc.get("inference_ms"),
        exif_gps=doc.get("exif_gps"),
        created_at=doc.get("created_at"),
    )


@router.post("/priority", response_model=PriorityPredictResponse)
def predict_priority(
    payload: PriorityPredictRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> PriorityPredictResponse:
    """Predict complaint severity level (Low, Medium, High, Critical)."""
    result = get_priority_service().predict(
        title=payload.title,
        description=payload.description,
        category=payload.category,
        detected_labels=payload.detected_labels,
        detection_count=payload.detection_count,
        top_confidence=payload.top_confidence,
    )
    return PriorityPredictResponse(**result)
