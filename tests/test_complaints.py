"""Complaint CRUD, image upload, filtering, RBAC, and notification tests."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from tests.conftest import register_and_login


def test_complaint_lifecycle_and_rbac(
    client: TestClient, db_handle, sample_pothole_image: Path
) -> None:
    citizen = register_and_login(client, "c1@civiclens.in")
    admin = register_and_login(
        client,
        "a1@civiclens.in",
        role="admin",
        admin_invite_code="pytest-admin-invite-code",
    )
    c_headers = {"Authorization": f"Bearer {citizen['access_token']}"}
    a_headers = {"Authorization": f"Bearer {admin['access_token']}"}

    # 1. Submit complaint
    create_resp = client.post(
        "/api/complaints",
        headers=c_headers,
        json={
            "title": "Deep pothole near Shivajinagar school",
            "description": "Large pothole causing traffic slowdown and accident risk.",
            "category": "road_damage",
            "location": {
                "address": "JM Road, Shivajinagar",
                "ward": "Shivajinagar",
                "city": "Pune",
                "latitude": 18.5308,
                "longitude": 73.8475,
            },
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    complaint = create_resp.json()
    cid = complaint["id"]
    assert complaint["status"] == "pending"
    assert complaint["priority"] in ("High", "Critical")

    # 2. Upload real image and verify AI analysis + DB record
    with sample_pothole_image.open("rb") as f:
        img_resp = client.post(
            f"/api/complaints/{cid}/image",
            headers=c_headers,
            files={"file": (sample_pothole_image.name, f, "image/jpeg")},
        )
    assert img_resp.status_code == 200, img_resp.text
    updated = img_resp.json()
    assert updated["image_path"] is not None
    assert updated["ai_prediction_id"] is not None
    assert updated["ai_summary"]["detection_count"] >= 1
    assert db_handle["model_predictions"].count_documents({}) == 1

    # 3. Filter complaints by category & status
    filtered = client.get(
        "/api/complaints?category=road_damage&status=pending",
        headers=c_headers,
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1

    empty_filter = client.get(
        "/api/complaints?category=garbage&status=resolved",
        headers=c_headers,
    )
    assert empty_filter.status_code == 200
    assert empty_filter.json()["total"] == 0

    # 4. View by ID
    by_id = client.get(f"/api/complaints/{cid}", headers=c_headers)
    assert by_id.status_code == 200
    assert by_id.json()["id"] == cid

    # 5. Citizen cannot update status or delete
    forb_status = client.patch(
        f"/api/complaints/{cid}/status",
        headers=c_headers,
        json={"status": "resolved"},
    )
    assert forb_status.status_code == 403

    forb_del = client.delete(f"/api/complaints/{cid}", headers=c_headers)
    assert forb_del.status_code == 403

    # 6. Admin updates status -> creates notification for citizen
    ok_status = client.patch(
        f"/api/complaints/{cid}/status",
        headers=a_headers,
        json={"status": "in_progress", "resolution_note": "PMC repair crew dispatched"},
    )
    assert ok_status.status_code == 200
    assert ok_status.json()["status"] == "in_progress"

    notifs = client.get("/api/notifications", headers=c_headers)
    assert notifs.status_code == 200
    assert len(notifs.json()) >= 3

    # 7. Admin deletes complaint
    ok_del = client.delete(f"/api/complaints/{cid}", headers=a_headers)
    assert ok_del.status_code == 200
    assert ok_del.json()["deleted"] is True

    after_del = client.get(f"/api/complaints/{cid}", headers=c_headers)
    assert after_del.status_code == 404


def test_cross_citizen_complaint_privacy_and_orphan_cleanup(
    client: TestClient, db_handle, sample_pothole_image: Path
) -> None:
    cit_a = register_and_login(client, "priv_a@civiclens.in")
    cit_b = register_and_login(client, "priv_b@civiclens.in")
    admin = register_and_login(
        client, "priv_admin@civiclens.in", role="admin", admin_invite_code="pytest-admin-invite-code"
    )
    h_a = {"Authorization": f"Bearer {cit_a['access_token']}"}
    h_b = {"Authorization": f"Bearer {cit_b['access_token']}"}
    h_adm = {"Authorization": f"Bearer {admin['access_token']}"}

    cid = client.post(
        "/api/complaints",
        headers=h_a,
        json={"title": "Private pothole near home", "description": "Testing isolation", "category": "road_damage"},
    ).json()["id"]
    with sample_pothole_image.open("rb") as f:
        up = client.post(
            f"/api/complaints/{cid}/image",
            headers=h_a,
            files={"file": (sample_pothole_image.name, f, "image/jpeg")},
        )
    assert up.status_code == 200
    pred_id = up.json()["ai_prediction_id"]

    # Citizen B cannot fetch Citizen A's complaint or list it or inspect its AI prediction
    assert client.get(f"/api/complaints/{cid}", headers=h_b).status_code == 403
    assert client.get("/api/complaints", headers=h_b).json()["total"] == 0
    assert client.get(f"/api/ai/predictions/{pred_id}", headers=h_b).status_code == 403

    # Admin delete cleans up notifications & model_predictions orphans
    assert client.delete(f"/api/complaints/{cid}", headers=h_adm).status_code == 200
    assert db_handle["notifications"].count_documents({}) == 0
    assert db_handle["model_predictions"].count_documents({}) == 0


def test_upload_validation_rejects_invalid_files(client: TestClient) -> None:
    citizen = register_and_login(client, "c2@civiclens.in")
    headers = {"Authorization": f"Bearer {citizen['access_token']}"}
    cid = client.post(
        "/api/complaints",
        headers=headers,
        json={"title": "Test validation", "description": "Testing invalid uploads"},
    ).json()["id"]

    bad_ext = client.post(
        f"/api/complaints/{cid}/image",
        headers=headers,
        files={"file": ("notes.txt", b"plain text", "text/plain")},
    )
    assert bad_ext.status_code == 415

    empty_file = client.post(
        f"/api/complaints/{cid}/image",
        headers=headers,
        files={"file": ("empty.jpg", b"", "image/jpeg")},
    )
    assert empty_file.status_code == 400

    corrupt = client.post(
        f"/api/complaints/{cid}/image",
        headers=headers,
        files={"file": ("fake.jpg", b"not-a-real-jpeg", "image/jpeg")},
    )
    assert corrupt.status_code == 400


def test_nearby_complaints_privacy_and_image_sha256(
    client: TestClient, sample_pothole_image: Path
) -> None:
    cit_a = register_and_login(client, "near_a@civiclens.in")
    cit_b = register_and_login(client, "near_b@civiclens.in")
    h_a = {"Authorization": f"Bearer {cit_a['access_token']}"}
    h_b = {"Authorization": f"Bearer {cit_b['access_token']}"}

    created = client.post(
        "/api/complaints",
        headers=h_a,
        json={
            "title": "Deep pothole outside school gate",
            "description": "Hazardous crater affecting morning traffic",
            "category": "road_damage",
            "location": {
                "address": "FC Road",
                "ward": "Shivajinagar",
                "city": "Pune",
                "latitude": 18.5308,
                "longitude": 73.8475,
            },
        },
    )
    assert created.status_code == 201
    cid = created.json()["id"]

    with sample_pothole_image.open("rb") as f:
        up = client.post(
            f"/api/complaints/{cid}/image",
            headers=h_a,
            files={"file": (sample_pothole_image.name, f, "image/jpeg")},
        )
    assert up.status_code == 200
    sha = up.json().get("image_sha256")
    assert isinstance(sha, str) and len(sha) == 64

    nearby = client.get(
        "/api/complaints/nearby?latitude=18.5312&longitude=73.8479&category=road_damage&radius_km=0.35",
        headers=h_b,
    )
    assert nearby.status_code == 200, nearby.text
    n_body = nearby.json()
    assert n_body["nearby_open_count"] == 1
    assert n_body["same_category_open_count"] == 1
    summary = n_body["items"][0]
    assert summary["distance_m"] < 150
    assert summary["ward"] == "Shivajinagar"
    for private_key in ("user_id", "email", "title", "description", "image_path"):
        assert private_key not in summary
