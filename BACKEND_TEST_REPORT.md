# CivicLens AI — Backend API Verification Report

**Framework:** FastAPI + PyMongo (`mongodb://127.0.0.1:27017`, DB `civiclens_ai`) + Swagger (`/docs`)  
**Automated Pytest Run (`pytest -v`):** **`13 passed in 96.26s`**  
**Live Server Checks:** Executed against `http://127.0.0.1:8000` with temporary tagged records cleaned post-run.

---

## Endpoint Verification Matrix

| Endpoint | Method | Verified Positive Behavior | Verified Negative / Security Behavior | Status |
|---|---|---|---|---|
| `/health` | `GET` | `200` (`mongodb_connected: true`, 3 YOLO models loaded, `priority_mode: rule_based_fallback`) | Degrades cleanly if MongoDB ping fails | **PASS** |
| `/api/public/stats` | `GET` | `200` real MongoDB counts + `model_predictions` count + loaded models; zero PII | Graceful fallback counts on DB error | **PASS** |
| `/api/auth/register` | `POST` | `201` citizen & admin (with `ADMIN_INVITE_CODE`), `bcrypt` hash, signed JWT | `409` duplicate email; `403` wrong admin invite code; `422` short password | **PASS** |
| `/api/auth/login` | `POST` | `200` signed JWT + user profile | `401` wrong password or unknown email | **PASS** |
| `/api/auth/me` | `GET`, `PATCH` | `200` profile read & `PATCH` full name update (`Updated Name`) | `401` missing/invalid Bearer JWT | **PASS** |
| `/api/complaints` | `POST`, `GET` | `201` complaint creation + auto priority; `200` filtered/paginated list | `401` unauth; `422` short title; **Fixed:** citizens restricted strictly to own rows | **PASS** |
| `/api/complaints/{id}` | `GET`, `DELETE` | `200` detail & admin cascade delete (complaint + notifications + predictions + file) | `400` bad ObjectId; `404` missing ID; **Fixed:** `403` cross-citizen read & citizen delete | **PASS** |
| `/api/complaints/{id}/image` | `POST` | `200` PIL verify + UUID save + YOLOv11n inference + priority recompute + notification | `400` empty/corrupt JPEG; `415` `.txt`/non-image; `403` non-owner citizen; `413` > `MAX_UPLOAD_MB` | **PASS** |
| `/api/complaints/{id}/status` | `PATCH` | `200` admin status update + resolution note + `status_updated` citizen notification | `403` for non-admin citizen | **PASS** |
| `/api/ai/models` | `GET` | `200` lists active CUDA/CPU device, loaded models, and unavailable models | `401` unauthenticated | **PASS** |
| `/api/ai/detect` | `POST` | `200` multi-model or task-filtered detections + `model_predictions` logging; skips missing models cleanly | `400` invalid image bytes or unknown task name; `401` unauth | **PASS** |
| `/api/ai/predictions/{id}` | `GET` | `200` returns stored `bbox_xyxy` and labels | `400` bad ObjectId; `404` missing; **Fixed:** `403` cross-citizen access blocked | **PASS** |
| `/api/ai/priority` | `POST` | `200` predicts `Low`/`Medium`/`High`/`Critical` (`0–100`) with reasons & `mode` | `401` unauthenticated | **PASS** |
| `/api/notifications` | `GET` | `200` returns user-scoped notifications sorted newest first | `401` unauthenticated | **PASS** |
| `/api/notifications/{id}/read` | `PATCH` | `200` marks read (`is_read: true`) | `400` bad ID; `403` another user's alert; `404` missing | **PASS** |
| `/api/genai/status` | `GET` | `200` shows FAISS readiness (`19 chunks`) & active provider (`gemini`) without leaking keys | Never prints secrets | **PASS** |
| `/api/genai/chat` | `POST` | `200` grounded EN/GU/HI answer + source chips + privacy-scoped tracking | `401` unauth; `503` when no key set (no fake prose); `privacy_blocked=true` for Citizen B | **PASS** |
| `/api/genai/draft-complaint` | `POST` | `200` structured title/description/category/tips in EN/GU/HI | `401` unauth; `422` < 5 chars raw text; `503` when no key set | **PASS** |
| `/api/genai/history` | `GET`, `DELETE` | `200` user-isolated message history & deletion | `401` unauthenticated | **PASS** |
