"""AI detection and priority prediction schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from backend.schemas.complaints import ComplaintCategory, PriorityLevel


class DetectionBox(BaseModel):
    task: str
    civic_category: ComplaintCategory
    class_id: int
    class_name: str
    display_label: str
    confidence: float = Field(ge=0.0, le=1.0)
    bbox_xyxy: list[float]
    bbox_xywh_norm: list[float]


class ExifGpsSchema(BaseModel):
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)


class AIDetectResponse(BaseModel):
    ok: bool
    prediction_id: str | None = None
    image_size: dict[str, int] | None = None
    detected_category: ComplaintCategory | None = None
    top_confidence: float | None = None
    detection_count: int = 0
    detections: list[DetectionBox] = Field(default_factory=list)
    available_models: list[str] = Field(default_factory=list)
    skipped_tasks: dict[str, str] = Field(default_factory=dict)
    needs_human_confirmation: bool = False
    confirmation_reason: str | None = None
    inference_ms: float | None = None
    exif_gps: ExifGpsSchema | None = None
    created_at: datetime | None = None


class AIModelsStatusResponse(BaseModel):
    device: str
    loaded_models: dict[str, Any]
    unavailable_models: dict[str, str]


class PriorityPredictRequest(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    description: str = Field(default="", max_length=3000)
    category: ComplaintCategory = "other"
    detected_labels: list[str] = Field(default_factory=list)
    detection_count: int = Field(default=0, ge=0)
    top_confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class PriorityPredictResponse(BaseModel):
    priority: PriorityLevel
    score: int = Field(ge=0, le=100)
    mode: Literal["ml_model", "rule_based_fallback"]
    reasons: list[str]
