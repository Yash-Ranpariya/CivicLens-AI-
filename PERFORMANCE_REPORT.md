# CivicLens AI — Performance Benchmark Report (Phase 8 Updated)

**Environment:** Local Windows host · FastAPI Uvicorn (`127.0.0.1:8000` + verified `8005 --workers 2`), Local MongoDB (`127.0.0.1:27017`), `NVIDIA GeForce RTX 3050 Laptop GPU` (`4096 MiB` VRAM).

---

## 1. Observed Backend & AI Latency Measurements (Post-Phase 8 Verification)

| Operation | Sample Input | Measured Latency (ms) | Notes |
|---|---|---|---|
| `GET /health` | API + MongoDB ping + model status | `19.44 ms` | Warm health check |
| `GET /api/public/stats` | Live MongoDB aggregations | `10.64 ms` | Covered by MongoDB status/category indexes |
| `POST /api/auth/login` | Email + `bcrypt` (`12` rounds) verify | `207.59 ms` | Expected bcrypt CPU hashing cost |
| `POST /api/complaints` | JSON insert + priority + notification | `4.58` – `6.27 ms` | Fast MongoDB write latency |
| `POST /api/complaints/{id}/image` (Pothole `720×720`) | Upload verify + disk save + all 3 YOLOv11n models | `168.91 ms` | Warm GPU multi-model pass |
| `POST /api/complaints/{id}/image` (Garbage `4000×1824`) | Upload verify + disk save + 3 YOLOv11n models | `296.76 ms` | Handles 7.3 MP photos cleanly |
| `POST /api/complaints/{id}/image` (Water `640×640`) | Upload verify + disk save + 3 YOLOv11n models | `77.49 ms` | Sub-80ms warm GPU multi-model pass |
| `POST /api/genai/chat` | Live Gemini + FAISS RAG (`4` retrieved sources) | `6151.24 ms` | Network-bound on upstream Gemini API |
| `POST /api/genai/draft-complaint` | Live Gemini structured Gujarati drafting | `2618.04 ms` | Network-bound on upstream Gemini API |
| `10` Concurrent `GET /health` Requests | Parallel `ThreadPoolExecutor(10)` | **`10/10` `200 OK`**, max **`42.72 ms`** | Zero contention errors |

---

## 2. Frontend Production Bundle Optimization (`React.lazy` + `Suspense`)

Implemented route-level and heavy-component code splitting across [frontend/src/App.tsx](file:///c:/Users/yashr/Downloads/civil/frontend/src/App.tsx), [frontend/src/pages/ComplaintDetailPage.tsx](file:///c:/Users/yashr/Downloads/civil/frontend/src/pages/ComplaintDetailPage.tsx), and [frontend/src/pages/ReportComplaintPage.tsx](file:///c:/Users/yashr/Downloads/civil/frontend/src/pages/ReportComplaintPage.tsx):

- **Initial JS Bundle (`index` chunk) Before:** `884.25 kB` (`249.68 kB` gzip) — triggered Vite `> 500 kB` chunk warning.
- **Initial JS Bundle (`index` chunk) After (`vite v6.4.6` built in `8.87s`):** **`236.92 kB` (`74.94 kB` gzip)** — **`-73.2%` raw reduction (`-70.0%` gzip)** with **zero Vite >500 kB chunk warnings**.

### Key Split Production Chunks (`dist/assets/`)
- `index-DNKXlWUG.js`: **`236.92 kB`** (`74.94 kB` gzip) — Core shell & landing route only
- `AdminDashboardPage-DwDgBa69.js`: **`416.12 kB`** (`114.11 kB` gzip) — Lazy-loaded Recharts & municipal analytics (admin only)
- `ComplaintMap-D6TE9qfS.js`: **`151.92 kB`** (`44.51 kB` gzip) — Lazy-loaded Leaflet/OpenStreetMap widget
- `AiAssistantPage-B-yLroBk.js`: **`18.05 kB`** (`5.99 kB` gzip) — Lazy-loaded GenAI RAG assistant
- `ReportComplaintPage-C4UzbsqC.js`: **`14.92 kB`** (`4.75 kB` gzip) — Lazy-loaded complaint intake form
- `ComplaintsListPage-BPrSJlDr.js`: **`12.26 kB`** (`3.68 kB` gzip) — Lazy-loaded complaints table/cards
- `CitizenDashboardPage-BwaM3bDk.js`: **`9.06 kB`** (`3.05 kB` gzip) — Lazy-loaded citizen portal
- `ComplaintDetailPage-BgQRF6ah.js`: **`7.97 kB`** (`2.85 kB` gzip) — Lazy-loaded detail timeline
- `AuthPage-JxYtfzSF.js`, `AiInspectorPage-moIMB-q7.js`, `MapExplorerPage-DmtoNlHp.js`, `ProfilePage-CvlJBs5l.js`: `4.20` – `5.82 kB` each
- `index-B4qlkAeo.css`: `45.10 kB` (`12.93 kB` gzip)
- `dist/index.html`: `1.28 kB` (`0.71 kB` gzip)
