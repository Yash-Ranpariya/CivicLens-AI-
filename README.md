# CivicLens AI — Smart City Civic Infrastructure Platform

CivicLens AI is an end-to-end civic technology platform combining **computer vision (YOLOv11n / YOLOv11s)**, **FastAPI + MongoDB + Redis rate limiting**, **OpenStreetMap / Leaflet**, and a **React + TypeScript + Tailwind CSS** enterprise frontend for municipal issue reporting, AI visual verification, and administrative triage.

---

## Architecture Overview

```text
data/              # Raw, processed (incl. v2 cleaned datasets), custom, and metadata
models/            # Trained YOLO weights (pothole YOLO11n, garbage YOLO11s v2, water_leakage YOLO11s v2) + backups
inference/         # Thread-safe CivicLensPredictor with EXIF GPS extraction & inference timing
backend/           # FastAPI API, JWT auth + RBAC, Redis rate limiting, MongoDB collections, /docs
frontend/          # Code-split React 18 + Router v7 + Vite + TypeScript + Tailwind CSS application
scripts/           # Dataset download, v1/v2 build & forensic audit, validation, and YOLO training scripts
tests/             # Pytest suite (AI, auth, complaints/nearby, GenAI RAG, multi-worker Redis rate limiting)
```

---

## Quickstart

### 1. Backend (FastAPI + MongoDB)

```bash
# Activate Python environment
.venv\Scripts\activate

# Configure environment (.env) from .env.example
# Required in production: MONGO_URI, JWT_SECRET_KEY, ADMIN_INVITE_CODE

# Run FastAPI server (Swagger UI at http://127.0.0.1:8000/docs)
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Verify backend tests:
```bash
pytest -v
```

### 2. Frontend (React + Vite + TypeScript + Tailwind)

```bash
cd frontend
npm install
npm run dev
```

- Development server runs at `http://localhost:5173` and proxies `/api`, `/health`, and `/uploads` to `http://127.0.0.1:8000`.
- Production build: `npm run build` (`tsc -b && vite build`).

---

## Core Capabilities

- **Public Civic Landing Page (`/`)**: Editorial municipal overview sourced with live telemetry from `GET /api/public/stats`, custom optical aperture intro, topographic backdrop, and real YOLOv11n detection showcase video.
- **Citizen Portal (`/dashboard`, `/report`)**: Drag-and-drop & mobile camera upload, optional live AI detection preview (`POST /api/ai/detect`) with automatic JPEG EXIF GPS extraction, privacy-safe nearby open-report hotspot warnings (`GET /api/complaints/nearby`), distinct AI prediction vs. user-confirmed category, GPS + Leaflet pin placement, complaint status timeline, and notification alerts.
- **GenAI Civic Assistant (`/assistant`)**: Multilingual (`English`, `ગુજરાતી`, `हिन्दी`) RAG assistant backed by FAISS (`knowledge_base/*.md`), privacy-scoped MongoDB complaint tracking, and AI Complaint Writer with one-click `/report` prefill.
- **AI Visual Inspection (`/ai-inspector`, `/complaints/:id`)**: Side-by-side and SVG bounding-box inspection (`bbox_xyxy`, confidence %, inference latency, detection count, loaded YOLO metadata) backed by persisted `model_predictions`.
- **Municipal Operations (`/admin`, `/complaints`, `/map`)**: Real-data intake/resolution trend charts (`Recharts`), ward/category distribution, searchable/sortable queue with mobile card layout & desktop table, OpenStreetMap markers (`Leaflet`), RBAC status updates, and confirmation-guarded deletes.

---

## Documentation Index

- GenAI Assistant & RAG Guides: [GENAI_ARCHITECTURE.md](GENAI_ARCHITECTURE.md), [RAG_SETUP.md](RAG_SETUP.md), [GENAI_TEST_REPORT.md](GENAI_TEST_REPORT.md)
- Design System & UI Tokens: [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md)
- Responsive Verification Report (6 Viewports): [RESPONSIVE_TEST_REPORT.md](RESPONSIVE_TEST_REPORT.md)
- REST API Reference: [API_DOCUMENTATION.md](API_DOCUMENTATION.md)
- Backend Setup Guide: [BACKEND_SETUP.md](BACKEND_SETUP.md)
- Model Training, Evaluation & Card: [MODEL_TRAINING_REPORT.md](MODEL_TRAINING_REPORT.md), [MODEL_EVALUATION_REPORT.md](MODEL_EVALUATION_REPORT.md), [MODEL_CARD.md](MODEL_CARD.md)
- Dataset Audit & Reports: [DATASET_REPORT.md](DATASET_REPORT.md), [DATASET_AUDIT_REPORT.md](DATASET_AUDIT_REPORT.md), [GARBAGE_DATASET_FIX_REPORT.md](GARBAGE_DATASET_FIX_REPORT.md), [WATER_LEAKAGE_DATASET_REPORT.md](WATER_LEAKAGE_DATASET_REPORT.md)
