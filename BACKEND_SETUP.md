# CivicLens AI — Backend Setup Guide (Phase 4)

## 1. Architecture Overview
- **Framework:** FastAPI (`docs_url="/docs"`, `redoc_url="/redoc"`)
- **Database:** MongoDB (`pymongo`) with 4 indexed collections:
  - `users` — citizen & admin accounts with `bcrypt` password hashes
  - `complaints` — reported civic issues, geospatial location, priority, AI links, and workflow status
  - `notifications` — user notifications on submission, AI analysis, and status changes
  - `model_predictions` — persisted YOLO bounding-box detections, model availability, and confidence metadata
- **AI Vision Integration:** Reuses trained YOLO11n weights via [inference/predictor.py](inference/predictor.py):
  - `models/pothole/best.pt` (`D00`, `D10`, `D20`, `D40`)
  - `models/garbage/best.pt` (`10` consolidated litter classes)
  - `models/water_leakage/best.pt` (`'0'` water leakage)
- **Priority Service:** [backend/services/priority_service.py](backend/services/priority_service.py) exposes `PriorityService` (`ml_model` if `PRIORITY_MODEL_PATH` exists, otherwise deterministic `rule_based_fallback` returning `Low` / `Medium` / `High` / `Critical`).

---

## 2. Environment Configuration

1. Ensure MongoDB is running locally (default `mongodb://127.0.0.1:27017`) or use MongoDB Atlas.
2. Copy `.env.example` to `.env` (git-ignored) and set strong secrets:
   ```powershell
   Copy-Item .env.example .env
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
   Required production variables in `.env`:
   - `ENVIRONMENT=production` (or `development` locally)
   - `MONGO_URI=mongodb://127.0.0.1:27017`
   - `MONGO_DB_NAME=civiclens_ai`
   - `JWT_SECRET_KEY=<generated-random-secret>`
   - `ADMIN_INVITE_CODE=<your-admin-bootstrap-secret>`

---

## 3. Install & Run Backend

```powershell
# Activate workspace virtual environment
.\.venv\Scripts\Activate.ps1

# Install dependencies (already installed in .venv)
pip install -r requirements.txt

# Start FastAPI server with Swagger UI at http://127.0.0.1:8000/docs
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## 4. Run Automated Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
Tests run against an isolated `mongomock` database with temporary upload folders and exercise real trained YOLO models on held-out test images.
