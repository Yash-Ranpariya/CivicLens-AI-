# CivicLens AI — Phase 6 GenAI Assistant Test Report

**Date:** 2026-12-23  
**Backend Pytest Suite (`pytest -v`):** `11 passed in 66.58s`  
**Frontend Build (`npm run build`):** `tsc -b && vite build` passed (`0` errors)

---

## 1. Test Scope & Exact Observed Results

| Verification Area | Status | Observed Output / Evidence |
|---|---|---|
| **FAISS RAG Ingestion (`scripts/ingest_knowledge_base.py`)** | Passed | Indexed `5` markdown sources into `19` chunks (`faiss.IndexFlatIP`, `992`-dim normalized local vectors) in `data/rag_index/`. |
| **Multilingual & Domain Retrieval (`test_faiss_rag_retrieval_and_unavailable_guard`)** | Passed | English (`D40`), Gujarati (`ખાડા`/`ફરિયાદ`), and Hindi (`कचरा`/`पानी रिसाव`) retrieved verified municipal docs; off-topic query (`"chocolate cake"`) returned `[]` (`information_available=False`). |
| **Authentication & Missing-Key Safety (`test_genai_status_auth_and_missing_key_behavior`)** | Passed | Unauthenticated calls returned `401`; `GET /api/genai/status` exposed zero secrets; unconfigured LLM key returned HTTP `503` instead of fabricating fake prose. |
| **MongoDB Complaint Tracking & Citizen Privacy (`test_tracking_privacy_multilingual_chat_and_writer`)** | Passed | Citizen A retrieved real DB status (`pending`, `officially_resolved=False`); Citizen B querying Citizen A's complaint ID was blocked (`privacy_blocked=True`, `tracked_complaints=[]`). |
| **AI Complaint Writer & Chat History (`test_tracking_privacy_multilingual_chat_and_writer`)** | Passed (via `_SpyGroundedLLM` integration test double) | Verified Gujarati (`gu`) and Hindi (`hi`) structured drafting, user-scoped `genai_messages` persistence (`4` messages), and `DELETE /api/genai/history`. |
| **Live External LLM Provider Call (`GEMINI_API_KEY` / `OPENAI_API_KEY` / `GROQ_API_KEY`)** | **Pending User API Key** | Environment inspection showed all external LLM keys currently `NOT_SET` and local `ollama` not installed. Zero fake responses were returned. |
| **Responsive UI Check (`/assistant` on `1440×900`, `390×844`, `360×800`)** | Passed | `overflowPx: 0` (both Chat & Writer tabs), `hasChunks: true` (`19 chunks`), live Gujarati prompt switch verified, `errs: []`. |

---

## 2. How to Run Live External LLM Verification

Configure one real key in `.env` (never commit `.env`):

```env
GEMINI_API_KEY=your_real_gemini_api_key
```

Then restart FastAPI and test `/assistant` directly at `http://localhost:5173/assistant`, or query `/api/genai/chat` via `http://127.0.0.1:8000/docs`.
