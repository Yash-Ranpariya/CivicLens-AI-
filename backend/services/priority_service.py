"""Complaint priority prediction service (ML interface + documented rule-based fallback)."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

from backend.config import get_settings

logger = logging.getLogger(__name__)

CRITICAL_KEYWORDS = (
    "sinkhole",
    "collapse",
    "burst pipe",
    "main pipe",
    "flooding",
    "flooded",
    "electrocution",
    "live wire",
    "major accident",
    "hospital",
    "school",
    "highway",
    "sewage overflow",
)

HIGH_KEYWORDS = (
    "deep pothole",
    "pothole",
    "accident",
    "water leak",
    "leaking",
    "blocked drain",
    "sewer",
    "traffic signal",
    "broken glass",
    "overflowing",
    "hazardous",
    "urgent",
)

MEDIUM_KEYWORDS = (
    "crack",
    "garbage",
    "litter",
    "dumping",
    "street light",
    "sidewalk",
    "dirty",
    "uncollected",
)

BASE_CATEGORY_SCORES = {
    "water_leakage": 42,
    "road_damage": 38,
    "street_infrastructure": 34,
    "garbage": 26,
    "other": 20,
}


class PriorityService:
    """Predicts Low / Medium / High / Critical priority using an optional ML model or rule-based fallback."""

    def __init__(self) -> None:
        self.ml_model = None
        self.mode = "rule_based_fallback"
        settings = get_settings()
        if settings.priority_model_path.exists():
            try:
                import joblib  # type: ignore

                self.ml_model = joblib.load(settings.priority_model_path)
                self.mode = "ml_model"
            except Exception as exc:
                logger.warning(
                    "Priority ML model at %s failed to load (%s); using rule_based_fallback.",
                    settings.priority_model_path,
                    exc,
                )

    def predict(
        self,
        title: str,
        description: str = "",
        category: str = "other",
        detected_labels: list[str] | None = None,
        detection_count: int = 0,
        top_confidence: float = 0.0,
    ) -> dict[str, Any]:
        """Return priority level, numeric score (0-100), mode, and human-readable reasons."""
        if self.ml_model is not None and hasattr(self.ml_model, "predict"):
            text_blob = f"{title} {description} {category} {' '.join(detected_labels or [])}".strip()
            pred_label = str(self.ml_model.predict([text_blob])[0])
            if pred_label in ("Low", "Medium", "High", "Critical"):
                return {
                    "priority": pred_label,
                    "score": {"Low": 25, "Medium": 50, "High": 75, "Critical": 95}[pred_label],
                    "mode": "ml_model",
                    "reasons": ["Predicted by trained priority classifier"],
                }

        # Transparent, deterministic rule-based fallback
        reasons: list[str] = []
        score = BASE_CATEGORY_SCORES.get(category, 20)
        reasons.append(f"Base severity for category '{category}': +{score}")

        text = f"{title} {description}".lower()
        crit_hits = [kw for kw in CRITICAL_KEYWORDS if kw in text]
        high_hits = [kw for kw in HIGH_KEYWORDS if kw in text]
        med_hits = [kw for kw in MEDIUM_KEYWORDS if kw in text]

        if crit_hits:
            score += 38
            reasons.append(f"Critical safety keywords detected ({', '.join(crit_hits[:3])}): +38")
        elif high_hits:
            score += 24
            reasons.append(f"High-urgency keywords detected ({', '.join(high_hits[:3])}): +24")
        elif med_hits:
            score += 12
            reasons.append(f"Moderate issue keywords detected ({', '.join(med_hits[:3])}): +12")

        labels = set(detected_labels or [])
        if "D40" in labels or "Pothole (D40)" in labels:
            score += 16
            reasons.append("AI detected pothole hazard (D40): +16")
        if "0" in labels or "Water Leakage" in labels:
            score += 10
            reasons.append("AI detected active water leakage: +10")
        if "glass" in labels or "Glass" in labels:
            score += 10
            reasons.append("AI detected glass hazard: +10")

        if detection_count >= 3:
            score += 12
            reasons.append(f"Multiple detections ({detection_count} objects): +12")
        elif detection_count >= 1 and top_confidence >= 0.70:
            score += 6
            reasons.append(f"High-confidence AI verification ({top_confidence:.2f}): +6")

        score = max(0, min(100, int(score)))
        if score >= 85:
            priority = "Critical"
        elif score >= 60:
            priority = "High"
        elif score >= 35:
            priority = "Medium"
        else:
            priority = "Low"

        return {
            "priority": priority,
            "score": score,
            "mode": "rule_based_fallback",
            "reasons": reasons,
        }


@lru_cache
def get_priority_service() -> PriorityService:
    return PriorityService()
