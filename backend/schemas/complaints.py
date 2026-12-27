"""Complaint management Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

ComplaintCategory = Literal[
    "road_damage",
    "garbage",
    "water_leakage",
    "street_infrastructure",
    "other",
]
ComplaintStatus = Literal["pending", "in_progress", "resolved", "rejected"]
PriorityLevel = Literal["Low", "Medium", "High", "Critical"]


class LocationSchema(BaseModel):
    address: str | None = Field(default=None, max_length=250)
    ward: str | None = Field(default=None, max_length=80)
    city: str = Field(default="Pune", max_length=80)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)


class ComplaintCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    description: str = Field(min_length=5, max_length=3000)
    category: ComplaintCategory = "other"
    location: LocationSchema = Field(default_factory=LocationSchema)


class ComplaintStatusUpdateRequest(BaseModel):
    status: ComplaintStatus
    resolution_note: str | None = Field(default=None, max_length=1000)


class ComplaintResponse(BaseModel):
    id: str
    user_id: str
    title: str
    description: str
    category: ComplaintCategory
    status: ComplaintStatus
    priority: PriorityLevel
    priority_source: str
    priority_reasons: list[str]
    location: LocationSchema
    image_path: str | None = None
    image_sha256: str | None = None
    ai_prediction_id: str | None = None
    ai_summary: dict[str, Any] | None = None
    resolution_note: str | None = None
    created_at: datetime
    updated_at: datetime


class ComplaintListResponse(BaseModel):
    total: int
    skip: int
    limit: int
    items: list[ComplaintResponse]


class NearbyComplaintSummary(BaseModel):
    id: str
    category: ComplaintCategory
    status: ComplaintStatus
    priority: PriorityLevel
    distance_m: int = Field(ge=0)
    ward: str | None = None
    city: str = "Pune"
    created_at: datetime


class NearbyComplaintsResponse(BaseModel):
    radius_km: float
    nearby_open_count: int
    same_category_open_count: int
    items: list[NearbyComplaintSummary] = Field(default_factory=list)
