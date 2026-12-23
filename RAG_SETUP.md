# CivicLens AI — RAG Knowledge Base & FAISS Setup

## 1. Verified Knowledge Base Documents (`knowledge_base/`)

| Document | Verified Scope |
|---|---|
| `01_road_damage_reporting.md` | RDD2022 classes (`D00`, `D10`, `D20`, `D40`), evidence capture best practices, safety rules |
| `02_garbage_and_sanitation_reporting.md` | 10 consolidated TACO waste classes, framing & landmark guidance |
| `03_water_leakage_reporting.md` | Water leakage scope vs street infrastructure, hazard descriptions, safety cautions |
| `04_complaint_workflow_and_priority.md` | Auth, submission steps, MongoDB states (`pending`, `in_progress`, `resolved`, `rejected`), 4-tier priority rubric |
| `05_privacy_safety_and_assistant_scope.md` | Privacy isolation rules, anti-hallucination policy, explicit unavailable-info guardrails |

---

## 2. Ingestion, Chunking & Vector Indexing

Implemented in `backend/genai/rag.py` and runnable via CLI:

```bash
.\.venv\Scripts\python.exe scripts/ingest_knowledge_base.py
```

### Pipeline Stages
1. **Markdown Section Splitting (`split_markdown_sections`):** Splits documents by `##` section headings to retain semantic context (`section_title`).
2. **Overlapping Chunking (`chunk_markdown_documents`):** Slices sections exceeding `520` characters with `90`-character overlap and tags each chunk with `chunk_id`, `source_file`, `section_title`, and `chunk_index`.
3. **Embeddings & FAISS Index (`faiss.IndexFlatIP`):**
   - When `GEMINI_API_KEY` (`gemini-embedding-001`) or `OPENAI_API_KEY` (`text-embedding-3-small`) is configured and `RAG_EMBEDDING_PROVIDER` allows remote embeddings, dense normalized neural embeddings are indexed in FAISS.
   - Otherwise (`RAG_EMBEDDING_PROVIDER=auto` offline fallback or `local`), normalized 1–2 gram `TfidfVectorizer` vectors (`stop_words="english"`, `float32`) are indexed into `faiss.IndexFlatIP` (`992`-dim vectors across `19` verified chunks).
4. **Relevance Thresholding:** Queries scoring below `MIN_SIMILARITY_TFIDF` (`0.08`) or `MIN_SIMILARITY_DENSE` (`0.30`) return `[]` so out-of-scope questions trigger the explicit unavailable-information response rather than hallucinated citations.

### Generated Artifacts (`data/rag_index/`)
- `index.faiss` — Persisted `faiss.IndexFlatIP` index
- `chunks.json` — Chunk text and source metadata
- `vectorizer.pkl` — Fitted TF-IDF vectorizer (when using local index mode)
- `manifest.json` — Embedding mode, vector dimension, source list, chunk count, and build timestamp
