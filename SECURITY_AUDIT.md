# CivicLens AI — Security & Dependency Audit (Phase 8 Updated)

**Last Verified:** 2026-12-23 (Post-Phase 8 Upgrades & Regression)

## 1. Security Controls Verified

| Control | Implementation & Observed Behavior | Status |
|---|---|---|
| **Password Hashing** | `bcrypt` with 12 rounds and per-password random salt (`backend/security.py`), max 72-byte enforcement. | **PASS** |
| **JWT Authentication** | Signed `HS256` tokens with configurable `exp` (`1440` min default) and active-user MongoDB verification on every protected call (`401` on invalid/expired/missing tokens). | **PASS** |
| **Secret Management** | `ROBOFLOW_API_KEY`, `GEMINI_API_KEY`, `JWT_SECRET_KEY`, `ADMIN_INVITE_CODE`, and `REDIS_URL` loaded exclusively from `.env` (git-ignored in `.gitignore`); `PRODUCTION` environment raises if `JWT_SECRET_KEY` is blank. Never exposed in `/health` or `/api/genai/status`. | **PASS** |
| **Role-Based Access Control (RBAC)** | Admin registration requires timing-safe `ADMIN_INVITE_CODE` match (`403` on failure). Status updates & complaint deletion require `role="admin"` (`403` for citizens). | **PASS** |
| **Cross-Citizen Privacy Isolation** | Citizens cannot read (`GET /api/complaints/{id}` -> `403`), list (`GET /api/complaints`), inspect AI predictions (`GET /api/ai/predictions/{id}` -> `403`), or query GenAI tracking (`privacy_blocked: true`) for another citizen's complaint. Verified via `pytest` and live Scenario E. | **PASS** |
| **Upload Restrictions** | Whitelist extensions (`.jpg/.jpeg/.png/.webp`), MIME check, `MAX_UPLOAD_MB` cap (`413` above limit), PIL `verify()` + EXIF orientation validation, UUID filenames preventing path traversal. | **PASS** |
| **NoSQL Injection Hygiene** | All MongoDB queries use typed Pydantic schemas, validated `ObjectId` parsing (`400` on invalid ID), and structured equality filters (no raw user-supplied `$where`/dict queries). | **PASS** |
| **XSS Protection** | React JSX escaping on UI text; Leaflet tooltips explicitly HTML-escape `<` characters. | **PASS** |
| **Security Headers** | Middleware injects `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin` on every response. | **PASS** |
| **Distributed Rate Limiting (Phase 8)** | Sliding-window per-IP rate limiting (`backend/security.py`) on `/api/auth/register` (`20/min`), `/api/auth/login` (`30/min`), `/api/ai/detect` (`30/min`), `/api/genai/chat` (`30/min`), `/api/genai/draft-complaint` (`20/min`) via Redis atomic Lua `EVAL` (`ZREMRANGEBYSCORE / ZCARD / ZADD / PEXPIRE`) with sorted-set pipeline fallback (`_check_redis_sliding_window`), configurable `REDIS_URL`, `RATE_LIMIT_ENABLED`, and `RATE_LIMIT_FAIL_OPEN`. Verified via `tests/test_security_ratelimit.py` (`2 passed in 2.45s` across two simulated workers sharing a `FakeServer`) and a live 2-worker `uvicorn --workers 2` boot on port `8005` (`REDIS_URL=redis://127.0.0.1:6399/0` fail-open returned `[401, 401, 401, 401, 401, 401]`, zero `500`s). *(Production deployment must provision a reachable Redis instance in `REDIS_URL`.)* | **PASS (with Redis config in Prod)** |
| **Frontend NPM Production Dependencies (Phase 8)** | Upgraded `react-router-dom` & `react-router` from `6.28.0` to **`7.18.8`**. Re-ran `npm audit --omit=dev` -> **`found 0 vulnerabilities`** (`exit code 0`), removing the prior `1 high` and `1 moderate` advisories. | **PASS** |
