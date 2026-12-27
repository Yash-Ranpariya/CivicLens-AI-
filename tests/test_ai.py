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


def _make_exif_gps_jpeg(lat_deg: int, lat_min: int, lat_sec: float, lon_deg: int, lon_min: int, lon_sec: float) -> bytes:
    import io
    from PIL import Image
    from PIL.ExifTags import GPSTAGS, TAGS
    from PIL.TiffImagePlugin import IFDRational

    gps_tag_id = next(k for k, v in TAGS.items() if v == "GPSInfo")
    rev_gps = {v: k for k, v in GPSTAGS.items()}

    img = Image.new("RGB", (64, 64), color=(110, 115, 112))
    exif = Image.Exif()
    gps_ifd = {
        rev_gps["GPSLatitudeRef"]: "N",
        rev_gps["GPSLatitude"]: (IFDRational(lat_deg, 1), IFDRational(lat_min, 1), IFDRational(lat_sec)),
        rev_gps["GPSLongitudeRef"]: "E",
        rev_gps["GPSLongitude"]: (IFDRational(lon_deg, 1), IFDRational(lon_min, 1), IFDRational(lon_sec)),
    }
    exif[gps_tag_id] = gps_ifd
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif.tobytes())
    return buf.getvalue()


def test_prediction_get_preserves_flags_exif_gps_and_concurrency(
    client: TestClient,
    sample_pothole_image: Path,
) -> None:
    from concurrent.futures import ThreadPoolExecutor

    user = register_and_login(client, "exifuser@civiclens.in")
    headers = {"Authorization": f"Bearer {user['access_token']}"}

    # 1. Garbage/low-conf GET /predictions/{id} preserves needs_human_confirmation & inference_ms
    sample_garbage = sorted(Path("data/processed/garbage_v2/test/images").glob("*.jpg"))[0]
    with sample_garbage.open("rb") as f:
        g_resp = client.post(
            "/api/ai/detect?tasks=garbage",
            headers=headers,
            files={"file": (sample_garbage.name, f, "image/jpeg")},
        )
    assert g_resp.status_code == 200
    g_body = g_resp.json()
    assert g_body["inference_ms"] is not None and g_body["inference_ms"] >= 0
    assert g_body["needs_human_confirmation"] is True

    fetched = client.get(f"/api/ai/predictions/{g_body['prediction_id']}", headers=headers)
    assert fetched.status_code == 200
    f_body = fetched.json()
    assert f_body["needs_human_confirmation"] == g_body["needs_human_confirmation"]
    assert f_body["confirmation_reason"] == g_body["confirmation_reason"]
    assert f_body["inference_ms"] == g_body["inference_ms"]

    # 2. EXIF GPS extraction on real geotagged JPEG
    gps_jpg = _make_exif_gps_jpeg(18, 31, 50.88, 73, 50, 51.0)
    gps_resp = client.post(
        "/api/ai/detect?tasks=pothole",
        headers=headers,
        files={"file": ("field_exif.jpg", gps_jpg, "image/jpeg")},
    )
    assert gps_resp.status_code == 200
    gps = gps_resp.json().get("exif_gps")
    assert gps is not None
    assert abs(gps["latitude"] - 18.5308) < 0.001
    assert abs(gps["longitude"] - 73.8475) < 0.001

    # 3. Concurrent locked predictions on shared predictor
    from backend.services.ai_service import get_predictor

    predictor = get_predictor()
    img_bytes = sample_pothole_image.read_bytes()
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda _: predictor.predict(img_bytes, tasks=["pothole"]), range(4)))
    assert all(r["ok"] and r["detection_count"] >= 1 for r in results)
