# CivicLens AI — Phase 6 GenAI Assistant Architecture

The GenAI Civic Assistant extends CivicLens AI with Retrieval-Augmented Generation (RAG), privacy-isolated complaint tracking against MongoDB, structured multilingual complaint drafting, and multi-provider LLM support driven exclusively via environment variables.

---

## 1. Component Overview

```text
frontend/src/pages/AiAssistantPage.tsx
   ├─ Civic Chat & Tracking (en / gu / hi)
   └─ AI Complaint Writer ──► Prefills /report state
            │
            ▼  JWT Bearer Auth + REST
backend/routers/genai.py (/api/genai/*)
   ├── GET    /api/genai/status          (RAG readiness & provider state; zero secrets)
   ├── GET    /api/genai/history         (User-scoped chat history in MongoDB)
   ├── DELETE /api/genai/history         (User-scoped clear)
   ├── POST   /api/genai/chat            (RAG + MongoDB Tracking + LLM grounded reply)
   └── POST   /api/genai/draft-complaint (Structured complaint JSON in en/gu/hi)
            │
            ├── backend/genai/rag.py        (FAISS IndexFlatIP over knowledge_base/*.md)
            ├── backend/genai/tracking.py   (Privacy-checked MongoDB complaints lookup)
            └── backend/genai/llm_client.py (google-genai / OpenAI / Groq / Ollama)
```

---

## 2. Privacy & Safety Controls

1. **Strict Ownership Filtering (`backend/genai/tracking.py`):**
   - Resident requests (`role = "citizen"`) only query MongoDB documents where `user_id == current_user._id`.
   - When a citizen includes an explicit 24-hex complaint `ObjectId` owned by another resident, `extract_tracking_context` blocks access (`privacy_blocked = True`) and withholds title, location, and status from both the LLM prompt and UI cards.
2. **Zero Fabricated Responses (`backend/genai/llm_client.py`):**
   - If no live LLM API key (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `GROQ_API_KEY`, `LLM_API_KEY` + `LLM_BASE_URL`) or reachable Ollama instance is configured, `/api/genai/chat` and `/api/genai/draft-complaint` return HTTP `503` instead of returning canned or hardcoded prose.
   - System instructions enforce grounded-only facts, source citations (`[01_road_damage_reporting.md]`), explicit disclosure when verified information is unavailable, and never declare a complaint officially resolved unless MongoDB `status == "resolved"`.
3. **Secret Hygiene:**
   - API keys are read only via `backend/config.py` (`Settings`) from `.env` and are never returned by `/api/genai/status` or committed to Git.

---

## 3. Multilingual Support (`en`, `gu`, `hi`)

- **Frontend Selector:** Language toggle (`EN`, `ગુજરાતી`, `हिन्दी`) updates suggested questions, input placeholders, and request `language` parameter.
- **Cross-Lingual RAG Bridge:** `CROSS_LINGUAL_TERMS` in `backend/genai/rag.py` maps Gujarati and Hindi municipal terms during FAISS retrieval so queries in all three languages retrieve accurate municipal sections.
- **LLM Output Constraint:** `LANGUAGE_NAMES` instructs the LLM to reply and draft complaints strictly in the chosen language.
