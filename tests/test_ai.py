"""AI detection and priority prediction endpoint tests."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.services.ai_service import set_predictor_for_tests
from inference.predictor import CivicLensPredictor
from tests.conftest import register_and_login


def test_ai_models_and_real_detection(
    client: TestClient,
    db_handle,
    sample_pothole_image: Path,
    sample_water_image: Path,
) -> None:
    user = register_and_login(client, "aiuser@civiclens.in")
    headers = {"Authorization": f"Bearer {user['access_token']}"}

    models_resp = client.get("/api/ai/models", headers=headers)
    assert models_resp.status_code == 200
    loaded = models_resp.json()["loaded_models"]
    assert "pothole" in loaded
    assert "garbage" in loaded
    assert "water_leakage" in loaded

    # Real pothole detection
    with sample_pothole_image.open("rb") as f:
        det_resp = client.post(
            "/api/ai/detect?tasks=pothole",
            headers=headers,
            files={"file": (sample_pothole_image.name, f, "image/jpeg")},
        )
    assert det_resp.status_code == 200, det_resp.text
    body = det_resp.json()
    assert body["ok"] is True
    assert body["detected_category"] == "road_damage"
    assert body["detection_count"] >= 1
    first = body["detections"][0]
    assert first["class_name"] == "D40"
    assert 0.25 <= first["confidence"] <= 1.0
    assert len(first["bbox_xyxy"]) == 4

    # Real water leakage detection
    with sample_water_image.open("rb") as f:
        w_resp = client.post(
            "/api/ai/detect?tasks=water_leakage",
            headers=headers,
            files={"file": (sample_water_image.name, f, "image/jpeg")},
        )
    assert w_resp.status_code == 200
    w_body = w_resp.json()
    assert w_body["detected_category"] == "water_leakage"
    assert w_body["detection_count"] >= 1

    # Persisted in model_predictions collection
    assert db_handle["model_predictions"].count_documents({}) == 2


def test_ai_detect_handles_unavailable_model_gracefully(
    client: TestClient, sample_pothole_image: Path
) -> None:
    user = register_and_login(client, "graceful@civiclens.in")
    headers = {"Authorization": f"Bearer {user['access_token']}"}

    partial_predictor = CivicLensPredictor(
        model_paths={
            "pothole": Path("models/pothole/best.pt"),
            "water_leakage": Path("models/nonexistent_water/best.pt"),
        }
    )
    set_predictor_for_tests(partial_predictor)

    with sample_pothole_image.open("rb") as f:
        resp = client.post(
            "/api/ai/detect",
            headers=headers,
            files={"file": (sample_pothole_image.name, f, "image/jpeg")},
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "water_leakage" in body["skipped_tasks"]
    assert "pothole" in body["available_models"]
    assert all(d["task"] != "water_leakage" for d in body["detections"])


def test_priority_prediction_levels(client: TestClient) -> None:
    user = register_and_login(client, "prio@civiclens.in")
    headers = {"Authorization": f"Bearer {user['access_token']}"}

    cases = [
        (
            {
                "title": "Minor paper litter near park",
                "description": "Small wrapper on footpath",
                "category": "other",
            },
            "Low",
        ),
        (
            {
                "title": "Road crack near lane 4",
                "description": "Surface crack developing",
                "category": "road_damage",
            },
            "Medium",
        ),
        (
            {
                "title": "Deep pothole on main road",
                "description": "Causing near-accident for bikes",
                "category": "road_damage",
                "detected_labels": ["D40"],
                "detection_count": 2,
                "top_confidence": 0.78,
            },
            "High",
        ),
        (
            {
                "title": "Main pipe burst flooding school road",
                "description": "Severe water flooding near hospital junction",
                "category": "water_leakage",
                "detected_labels": ["0"],
                "detection_count": 3,
                "top_confidence": 0.91,
            },
            "Critical",
        ),
    ]
    for payload, expected in cases:
        r = client.post("/api/ai/priority", headers=headers, json=payload)
        assert r.status_code == 200
        assert r.json()["priority"] == expected
        assert r.json()["mode"] == "rule_based_fallback"
