# CivicLens AI — REST API Documentation

**Base URL:** `http://127.0.0.1:8000`  
**Interactive Docs:** `GET /docs` (Swagger UI) | `GET /redoc` (ReDoc)  
**Authentication:** `Authorization: Bearer <jwt_access_token>`

---

## 1. Health

### `GET /health`
Returns API liveness, MongoDB connectivity (`mongodb_connected`), loaded/unavailable YOLO models, and priority service mode.

---

## 2. Authentication (`/api/auth`)

### `POST /api/auth/register`
Registers a new user (`role` defaults to `"citizen"`). Registering `"admin"` requires a matching `admin_invite_code` when `ADMIN_INVITE_CODE` is configured (otherwise returns `403 Forbidden`).
- **Body:** `{ "email", "full_name", "password", "role": "citizen" | "admin", "admin_invite_code": "..." }`
- **Response (`201`):** `{ "access_token", "token_type": "bearer", "expires_in", "user": { "id", "email", "full_name", "role", "is_active", "created_at" } }`
- **Errors:** `409` duplicate email, `403` invalid admin invite code.

### `POST /api/auth/login`
Authenticates email + password via `bcrypt` and returns a signed JWT (`HS256`).
- **Body:** `{ "email", "password" }`
- **Errors:** `401` invalid credentials.

### `GET /api/auth/me` *(Auth required)*
Returns the authenticated user's profile.

---

## 3. Complaint Management (`/api/complaints`) *(Auth required)*

### `POST /api/complaints`
Submits a complaint, auto-assigns priority (`Low` / `Medium` / `High` / `Critical`), stores it in `complaints`, and creates a `complaint_submitted` notification.
- **Body:**
  ```json
  {
    "title": "Deep pothole near Shivajinagar school",
    "description": "Large pothole causing traffic slowdown",
    "category": "road_damage",
    "location": {
      "address": "JM Road",
      "ward": "Shivajinagar",
      "city": "Pune",
      "latitude": 18.5308,
      "longitude": 73.8475
    }
  }
  ```

### `POST /api/complaints/{complaint_id}/image`
Validates uploaded image (`.jpg`, `.jpeg`, `.png`, `.webp`, max `MAX_UPLOAD_MB`, PIL verification), saves it under `uploads/complaints/`, runs available YOLO models, logs to `model_predictions`, updates `ai_summary` and `priority`, and creates an `ai_analysis_complete` notification.
- **Auth:** Complaint owner or `admin` (`403` otherwise).

### `GET /api/complaints`
Lists complaints sorted newest-first with optional filters:
- Query params: `category`, `status` (`pending` | `in_progress` | `resolved` | `rejected`), `priority`, `mine_only` (`bool`), `skip`, `limit`.

### `GET /api/complaints/nearby`
Returns anonymized nearby open complaint counts and up to 5 closest open reports (`id`, `category`, `status`, `priority`, `distance_m`, `ward`, `city`, `created_at` — zero citizen PII) within `radius_km` to flag potential duplicate hazards.
- Query params: `latitude` (required), `longitude` (required), `category` (optional), `radius_km` (default `0.35`, max `5.0`).

### `GET /api/complaints/{complaint_id}`
Returns a single complaint (`400` invalid ObjectId, `404` not found).

### `PATCH /api/complaints/{complaint_id}/status` *(Admin only)*
Updates `status` and optional `resolution_note`, and creates a `status_updated` notification for the reporting citizen (`403` for citizens).

### `DELETE /api/complaints/{complaint_id}` *(Admin only)*
Deletes a complaint (`403` for citizens).

---

## 4. AI Detection & Priority (`/api/ai`) *(Auth required)*

### `GET /api/ai/models`
Lists loaded YOLO models (`pothole`, `garbage`, `water_leakage`), active compute device, and any unavailable models.

### `POST /api/ai/detect`
Runs available trained YOLO models on an uploaded image (`multipart/form-data` `file`), persists the result in `model_predictions`, and returns:
- `detected_category`: top detected civic category (`road_damage`, `garbage`, `water_leakage`, or `null` if `0` detections)
- `top_confidence`: highest detection score (or `null`)
- `detections`: list of `{ task, civic_category, class_id, class_name, display_label, confidence, bbox_xyxy, bbox_xywh_norm }`
- `needs_human_confirmation` & `confirmation_reason`: explicit confirmation flags when confidence `< 0.45`, `0` detections, or `garbage` category
- `inference_ms`: server inference latency in milliseconds
- `exif_gps`: optional real `{ latitude, longitude }` parsed from embedded JPEG EXIF metadata (never fabricated)
- `skipped_tasks`: any unavailable/missing models (never fabricates detections)
- Query params: `tasks` (e.g. `pothole,water_leakage`), `conf` (`0.05`–`0.95`), `complaint_id`.

### `GET /api/ai/predictions/{prediction_id}`
Returns a persisted AI prediction record (owner or `admin` only) including `needs_human_confirmation`, `confirmation_reason`, `inference_ms`, and `exif_gps`.

### `POST /api/ai/priority`
Evaluates complaint severity (`Low`, `Medium`, `High`, `Critical`), numeric score (`0–100`), `mode` (`ml_model` or `rule_based_fallback`), and explanation `reasons`.

---

## 5. Notifications (`/api/notifications`) *(Auth required)*

- `GET /api/notifications?unread_only=false&limit=50` — lists notifications for the authenticated user.
- `PATCH /api/notifications/{notification_id}/read` — marks a notification as read.
