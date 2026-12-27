"""AI object detection service wrapping trained CivicLens YOLO models."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.database import Database

from backend.config import get_settings
from inference.predictor import CivicLensPredictor

TASK_TO_CIVIC_CATEGORY: dict[str, str] = {
    "pothole": "road_damage",
    "garbage": "garbage",
    "water_leakage": "water_leakage",
}

DISPLAY_LABELS: dict[str, str] = {
    "D00": "Longitudinal Crack (D00)",
    "D10": "Transverse Crack (D10)",
    "D20": "Alligator Crack (D20)",
    "D40": "Pothole (D40)",
    "0": "Water Leakage",
}

_predictor: CivicLensPredictor | None = None


def get_predictor() -> CivicLensPredictor:
    """Return singleton CivicLensPredictor configured from environment paths."""
    global _predictor
    if _predictor is None:
        settings = get_settings()
        model_paths = {
            "pothole": settings.pothole_model_path,
            "garbage": settings.garbage_model_path,
            "water_leakage": settings.water_leakage_model_path,
        }
        _predictor = CivicLensPredictor(
            model_paths=model_paths,
            default_conf=settings.ai_default_conf,
            default_iou=settings.ai_default_iou,
        )
    return _predictor


def set_predictor_for_tests(predictor: CivicLensPredictor | None) -> None:
    """Allow tests to reset or inject a CivicLensPredictor instance."""
    global _predictor
    _predictor = predictor


def normalize_detections(raw_detections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Enrich raw YOLO detections with CivicLens civic_category and human-readable display_label."""
    normalized: list[dict[str, Any]] = []
    for det in raw_detections:
        cname = str(det["class_name"])
        task = str(det["task"])
        normalized.append(
            {
                "task": task,
                "civic_category": TASK_TO_CIVIC_CATEGORY.get(task, "other"),
                "class_id": int(det["class_id"]),
                "class_name": cname,
                "display_label": DISPLAY_LABELS.get(cname, cname.replace("_", " ").title()),
                "confidence": float(det["confidence"]),
                "bbox_xyxy": list(det["bbox_xyxy"]),
                "bbox_xywh_norm": list(det["bbox_xywh_norm"]),
            }
        )
    return normalized


def run_detection_and_persist(
    db: Database,
    image_bytes: bytes,
    source_filename: str,
    tasks: list[str] | None = None,
    conf: float | None = None,
    user_id: str | None = None,
    complaint_id: str | None = None,
) -> dict[str, Any]:
    """Run available trained YOLO models on image bytes and log result to model_predictions."""
    predictor = get_predictor()
    target_tasks = tasks or list(predictor.model_paths.keys())
    unknown = [t for t in target_tasks if t not in predictor.model_paths]
    if unknown:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown detection task(s): {', '.join(unknown)}. Valid: pothole, garbage, water_leakage.",
        )

    raw_result = predictor.predict(image_bytes, tasks=target_tasks, conf=conf)
    if not raw_result.get("ok"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=raw_result.get("error") or "Failed to process uploaded image.",
        )

    detections = normalize_detections(raw_result.get("detections", []))
    detected_category = detections[0]["civic_category"] if detections else None
    top_confidence = detections[0]["confidence"] if detections else None

    needs_confirmation = False
    confirmation_reason = None
    if not detections:
        needs_confirmation = True
        confirmation_reason = "No visual hazard exceeded confidence threshold; resident must select category manually."
    elif top_confidence is not None and top_confidence < 0.45:
        needs_confirmation = True
        confirmation_reason = (
            f"Moderate confidence ({top_confidence:.1%}); confirm category manually before submission."
        )
    elif detected_category == "garbage":
        needs_confirmation = True
        confirmation_reason = (
            "Waste detection spans fine-grained litter classes; verify the suggested Garbage category manually."
        )

    now = datetime.now(timezone.utc)

    doc = {
        "user_id": ObjectId(user_id) if user_id and ObjectId.is_valid(user_id) else None,
        "complaint_id": (
            ObjectId(complaint_id)
            if complaint_id and ObjectId.is_valid(complaint_id)
            else None
        ),
        "source_filename": source_filename,
        "image_size": raw_result.get("image_size"),
        "tasks_requested": target_tasks,
        "available_models": list(predictor.models.keys()),
        "skipped_tasks": raw_result.get("skipped_tasks", {}),
        "detected_category": detected_category,
        "top_confidence": top_confidence,
        "detection_count": len(detections),
        "detections": detections,
        "needs_human_confirmation": needs_confirmation,
        "confirmation_reason": confirmation_reason,
        "inference_ms": raw_result.get("inference_ms"),
        "exif_gps": raw_result.get("exif_gps"),
        "created_at": now,
    }
    inserted = db["model_predictions"].insert_one(doc)

    return {
        "ok": True,
        "prediction_id": str(inserted.inserted_id),
        "image_size": raw_result.get("image_size"),
        "detected_category": detected_category,
        "top_confidence": top_confidence,
        "detection_count": len(detections),
        "detections": detections,
        "available_models": list(predictor.models.keys()),
        "skipped_tasks": raw_result.get("skipped_tasks", {}),
        "needs_human_confirmation": needs_confirmation,
        "confirmation_reason": confirmation_reason,
        "inference_ms": raw_result.get("inference_ms"),
        "exif_gps": raw_result.get("exif_gps"),
        "created_at": now,
    }
