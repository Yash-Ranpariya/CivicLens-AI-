# CivicLens AI — GenAI Assistant & RAG Test Report

**LLM Provider:** Google Gemini (`gemini-3.5-flash-lite` with automatic transient `503`/`429` failover to `gemini-3.1-flash-lite`, `gemini-3.5-flash`)  
**Vector Store:** FAISS (`faiss.IndexFlatIP`, `3072`-dim `gemini-embedding-001` vectors, `19` chunks from `5` markdown documents)  
**Test Suite (`pytest tests/test_genai.py -v`):** **`4 passed in test suite`** (including `test_live_gemini_rag_tracking_and_multilingual_writer`)

---

## Verified Capabilities

1. **Live Multilingual RAG Grounding (EN / GU / HI):**
   - English query (`"How do I report a pothole D40?"`) scored `0.7522` cosine similarity against `01_road_damage_reporting.md`, returning grounded guidance citing `[01_road_damage_reporting.md]`.
   - Gujarati query (`"મારી ફરિયાદની સ્થિતિ કેવી રીતે તપાસવી?"`) scored `0.7461` against `04_complaint_workflow_and_priority.md`.
   - Hindi query (`"कचरा और पानी रिसाव की शिकायत कैसे करें?"`) scored `0.7715` (`03_water_leakage_reporting.md`) and `0.7631` (`02_garbage_and_sanitation_reporting.md`).
2. **Anti-Hallucination & Unavailable-Information Guard:**
   - Off-topic query (`"What is the recipe for chocolate cake?"`) scored `0.4803`, strictly filtered out by `MIN_SIMILARITY_DENSE = 0.60`, setting `information_available: false` and producing an explicit refusal stating municipal information is unavailable.
3. **Real MongoDB Complaint Tracking & Strict Citizen Privacy:**
   - Citizen A querying their complaint ID receives live MongoDB status (`pending`, `officially_resolved: false`).
   - Citizen B querying Citizen A's complaint ID is blocked (`privacy_blocked: true`, `tracked_complaints: []`) so private descriptions/addresses never enter Citizen B's LLM context or UI.
4. **AI Complaint Writer (Hindi & Gujarati Verified Live):**
   - Informal Hindi complaint converted to structured `category="garbage"` JSON (`title`, `description`, `evidence_tips`, `language="hi"`).
   - Informal Gujarati complaint in Scenario D converted to structured JSON and submitted directly into `POST /api/complaints` (`201 Created`).
5. **Conversation Persistence & Resilience:**
   - `GET /api/genai/history` and `DELETE /api/genai/history` operate strictly per authenticated `user_id`.
   - Multi-model transient failover recovered automatically when `gemini-3.5-flash-lite` experienced a temporary upstream Google API `503 UNAVAILABLE` spike during testing.
