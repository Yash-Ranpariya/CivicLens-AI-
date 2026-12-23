# CivicLens AI — End-to-End Scenario Test Report (Scenarios A–E)

**Execution Method:** Automated live HTTP lifecycle against running FastAPI (`http://127.0.0.1:8000`), real YOLOv11n models on CUDA, real Gemini (`gemini-3.5-flash-lite`), and live MongoDB (`civiclens_ai`), followed by complete cleanup of temporary test data.

---

## Scenario Results Summary

| Scenario | Workflow Tested | Observed Evidence & Timings | Result |
|---|---|---|---|
| **Scenario A: Pothole** | Citizen signup/login → submit complaint → upload `India_India_000043.jpg` + GPS `(18.528, 73.841)` → YOLO detect → Admin review & status update → Citizen checks update & notifications | `POST /complaints`: `201` (`5.11 ms`); AI detected `road_damage`, **`4` detections**, top conf `0.5662`, priority `Critical`; Admin visible: `true`; Admin status update → `in_progress` synced; Citizen notifications: `3`. | **PASS** |
| **Scenario B: Garbage** | Submit complaint → upload `batch_10_000050_id151.jpg` + GPS `(18.519, 73.855)` → YOLO detect → Admin review → Citizen tracking | `POST /complaints`: `201` (`4.71 ms`); AI detected `garbage`, **`3` detections**, top conf `0.7255`, priority `High`; Admin visible: `true`; status updated to `in_progress`. | **PASS** |
| **Scenario C: Water Leakage** | Submit complaint → upload `test_90_mp4-12.jpg` + GPS `(18.507, 73.808)` → YOLO detect → Admin review → Citizen tracking | `POST /complaints`: `201` (`10.03 ms`); AI detected `water_leakage`, **`1` detection**, top conf `0.9221`, priority `Critical`; Admin visible: `true`; status updated to `in_progress`. | **PASS** |
| **Scenario D: AI Assistant** | Gujarati Q&A (`"મારા વિસ્તારમાં રસ્તા પર ખાડાની ફરિયાદ કેવી રીતે નોંધાવવી?"`) → Gujarati complaint drafting → submit draft directly to `/api/complaints` | `/api/genai/chat`: `200` with **`4` RAG sources**; `/api/genai/draft-complaint`: `200` (`5.15 s`); Draft successfully filed into MongoDB (`201 Created`). | **PASS** |
| **Scenario E: Security & Privacy** | Citizen updates status / deletes complaint; Unauth calls; Citizen B fetches/lists Citizen A's complaint ID, uploads image to A, queries GenAI for A's ID | Citizen PATCH: `403`; Citizen DELETE: `403`; Citizen B `GET /complaints/{cid_a}`: **`403`**; Citizen B `GET /complaints` leak: **`false`**; Citizen B upload: `403`; Citizen B GenAI privacy guard: **`privacy_blocked: true`**. | **PASS** |
