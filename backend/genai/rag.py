"""FAISS-backed RAG ingestion, chunking, embedding, and retrieval service."""

from __future__ import annotations

import json
import pickle
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import faiss
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from backend.config import get_settings

# Cross-lingual query term helper for retrieving English municipal KB docs from Gujarati/Hindi queries
CROSS_LINGUAL_TERMS: dict[str, str] = {
    "ખાડા": "pothole road_damage D40 road crack",
    "ખાડો": "pothole road_damage D40 road crack",
    "રોડ": "road asphalt pavement crack D00 D10 D20 D40",
    "રસ્તો": "road pavement pothole",
    "કચરો": "garbage solid waste litter bins cardboard plastic",
    "ગંદકી": "garbage waste sanitation litter",
    "પાણી": "water leakage pipe main seepage drainage",
    "લીકેજ": "water leakage pipe burst",
    "ફરિયાદ": "complaint submit report category priority workflow",
    "સ્થિતિ": "complaint status pending in_progress resolved",
    "સ્ટેટસ": "complaint status pending in_progress resolved",
    "गड्ढा": "pothole road_damage D40 crack",
    "गड्ढे": "pothole road_damage D40 crack",
    "सड़क": "road asphalt pavement crack road_damage",
    "कचरा": "garbage solid waste litter bins plastic cardboard",
    "कूड़ा": "garbage waste litter sanitation",
    "पानी": "water leakage pipe seepage drainage",
    "रिसाव": "water leakage pipe burst",
    "शिकायत": "complaint submit report category priority workflow",
    "स्थिति": "complaint status pending in_progress resolved",
}

MIN_SIMILARITY_TFIDF = 0.08
MIN_SIMILARITY_DENSE = 0.30


@dataclass
class KnowledgeChunk:
    """Single indexed markdown section chunk with source provenance."""

    chunk_id: str
    source_file: str
    section_title: str
    chunk_index: int
    text: str


def split_markdown_sections(markdown_text: str, source_file: str) -> list[tuple[str, str]]:
    """Split markdown document into (section_title, section_body) tuples preserving headings."""
    lines = markdown_text.splitlines()
    doc_title = source_file
    current_section = "Overview"
    buffer: list[str] = []
    sections: list[tuple[str, str]] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("# ") and not stripped.startswith("##"):
            doc_title = stripped.lstrip("# ").strip()
            current_section = doc_title
            continue
        if stripped.startswith("## "):
            if buffer:
                body = "\n".join(buffer).strip()
                if body:
                    sections.append((current_section, body))
                buffer = []
            current_section = stripped.lstrip("# ").strip()
            continue
        buffer.append(line)

    if buffer:
        body = "\n".join(buffer).strip()
        if body:
            sections.append((current_section, body))
    return sections


def chunk_markdown_documents(
    kb_dir: Path, chunk_size: int = 520, overlap: int = 90
) -> list[KnowledgeChunk]:
    """Read verified markdown files under kb_dir and chunk with controlled character overlap."""
    if not kb_dir.exists():
        return []

    chunks: list[KnowledgeChunk] = []
    for md_path in sorted(kb_dir.glob("*.md")):
        raw_text = md_path.read_text(encoding="utf-8").strip()
        if not raw_text:
            continue
        sections = split_markdown_sections(raw_text, md_path.name)
        idx = 0
        for sec_title, sec_body in sections:
            full_text = f"{sec_title}\n{sec_body}".strip()
            if len(full_text) <= chunk_size:
                chunks.append(
                    KnowledgeChunk(
                        chunk_id=f"{md_path.stem}__c{idx}",
                        source_file=md_path.name,
                        section_title=sec_title,
                        chunk_index=idx,
                        text=full_text,
                    )
                )
                idx += 1
                continue

            start = 0
            while start < len(full_text):
                end = min(len(full_text), start + chunk_size)
                piece = full_text[start:end].strip()
                if piece:
                    chunks.append(
                        KnowledgeChunk(
                            chunk_id=f"{md_path.stem}__c{idx}",
                            source_file=md_path.name,
                            section_title=sec_title,
                            chunk_index=idx,
                            text=piece,
                        )
                    )
                    idx += 1
                if end >= len(full_text):
                    break
                start = max(start + 1, end - overlap)
    return chunks


def _expand_multilingual_query(query: str) -> str:
    additions = [english for token, english in CROSS_LINGUAL_TERMS.items() if token in query]
    if additions:
        return f"{query} {' '.join(additions)}"
    return query


def _try_remote_embeddings(texts: list[str]) -> tuple[np.ndarray, str] | None:
    """Compute normalized dense embeddings via Gemini or OpenAI when explicitly configured."""
    settings = get_settings()
    mode = settings.rag_embedding_provider.lower().strip()
    if mode == "local":
        return None

    gemini_key = (settings.gemini_api_key or settings.google_api_key).strip()
    if mode in ("auto", "gemini") and gemini_key:
        try:
            from google import genai

            client = genai.Client(api_key=gemini_key)
            vectors: list[list[float]] = []
            for text in texts:
                resp = client.models.embed_content(model="gemini-embedding-001", contents=text)
                vectors.append(list(resp.embeddings[0].values))
            arr = np.asarray(vectors, dtype="float32")
            faiss.normalize_L2(arr)
            return arr, "gemini-embedding-001"
        except Exception:
            if mode == "gemini":
                raise

    openai_key = settings.openai_api_key.strip()
    if mode in ("auto", "openai") and openai_key:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=openai_key)
            resp = client.embeddings.create(model="text-embedding-3-small", input=texts)
            arr = np.asarray([d.embedding for d in resp.data], dtype="float32")
            faiss.normalize_L2(arr)
            return arr, "text-embedding-3-small"
        except Exception:
            if mode == "openai":
                raise

    return None


class CivicKnowledgeRAG:
    """FAISS IndexFlatIP retriever over verified CivicLens municipal markdown docs."""

    def __init__(self, kb_dir: Path | None = None, index_dir: Path | None = None) -> None:
        settings = get_settings()
        self.kb_dir = kb_dir or settings.knowledge_base_dir
        self.index_dir = index_dir or settings.rag_index_dir
        self.chunks: list[KnowledgeChunk] = []
        self.index: faiss.Index | None = None
        self.vectorizer: TfidfVectorizer | None = None
        self.embedding_mode: str = "uninitialized"
        self.manifest: dict[str, Any] = {}

    def build_index(self) -> dict[str, Any]:
        """Ingest markdown files, chunk them, compute normalized embeddings, and write FAISS index."""
        chunks = chunk_markdown_documents(self.kb_dir)
        if not chunks:
            raise RuntimeError(f"No knowledge base markdown documents found in {self.kb_dir}")

        texts = [c.text for c in chunks]
        remote = _try_remote_embeddings(texts)
        self.index_dir.mkdir(parents=True, exist_ok=True)

        if remote is not None:
            vectors, model_name = remote
            self.vectorizer = None
            self.embedding_mode = model_name
        else:
            vectorizer = TfidfVectorizer(
                lowercase=True,
                stop_words="english",
                ngram_range=(1, 2),
                max_features=4096,
                sublinear_tf=True,
            )
            dense = vectorizer.fit_transform(texts).toarray().astype("float32")
            faiss.normalize_L2(dense)
            vectors = dense
            self.vectorizer = vectorizer
            self.embedding_mode = "local-tfidf-dense-faiss"
            with (self.index_dir / "vectorizer.pkl").open("wb") as f:
                pickle.dump(vectorizer, f)

        dim = int(vectors.shape[1])
        index = faiss.IndexFlatIP(dim)
        index.add(vectors)
        faiss.write_index(index, str(self.index_dir / "index.faiss"))

        chunks_payload = [asdict(c) for c in chunks]
        (self.index_dir / "chunks.json").write_text(
            json.dumps(chunks_payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        manifest = {
            "embedding_mode": self.embedding_mode,
            "vector_dim": dim,
            "source_files": sorted({c.source_file for c in chunks}),
            "chunk_count": len(chunks),
            "built_at": datetime.now(timezone.utc).isoformat(),
        }
        (self.index_dir / "manifest.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf-8"
        )

        self.chunks = chunks
        self.index = index
        self.manifest = manifest
        return manifest

    def ensure_loaded(self) -> None:
        """Load persisted FAISS index or build automatically if missing."""
        if self.index is not None and self.chunks:
            return
        idx_file = self.index_dir / "index.faiss"
        chunks_file = self.index_dir / "chunks.json"
        manifest_file = self.index_dir / "manifest.json"
        if not (idx_file.exists() and chunks_file.exists() and manifest_file.exists()):
            self.build_index()
            return

        self.index = faiss.read_index(str(idx_file))
        raw_chunks = json.loads(chunks_file.read_text(encoding="utf-8"))
        self.chunks = [KnowledgeChunk(**item) for item in raw_chunks]
        self.manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        self.embedding_mode = self.manifest.get("embedding_mode", "local-tfidf-dense-faiss")
        vec_file = self.index_dir / "vectorizer.pkl"
        if self.embedding_mode == "local-tfidf-dense-faiss" and vec_file.exists():
            with vec_file.open("rb") as f:
                self.vectorizer = pickle.load(f)

    def retrieve(self, query: str, top_k: int = 4) -> list[dict[str, Any]]:
        """Retrieve relevant knowledge base chunks above minimum cosine relevance threshold."""
        self.ensure_loaded()
        if not self.index or not self.chunks or not query.strip():
            return []

        expanded = _expand_multilingual_query(query.strip())
        if self.vectorizer is not None:
            q_vec = self.vectorizer.transform([expanded]).toarray().astype("float32")
            faiss.normalize_L2(q_vec)
            min_score = MIN_SIMILARITY_TFIDF
        else:
            remote = _try_remote_embeddings([expanded])
            if remote is None:
                # Re-index locally if API key was removed after earlier remote index build
                self.build_index()
                return self.retrieve(query, top_k=top_k)
            q_vec, _ = remote
            min_score = MIN_SIMILARITY_DENSE

        k = min(top_k, len(self.chunks))
        scores, indices = self.index.search(q_vec, k)
        results: list[dict[str, Any]] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or float(score) < min_score:
                continue
            chunk = self.chunks[int(idx)]
            results.append(
                {
                    "chunk_id": chunk.chunk_id,
                    "source_file": chunk.source_file,
                    "section_title": chunk.section_title,
                    "chunk_index": chunk.chunk_index,
                    "score": round(float(score), 4),
                    "text": chunk.text,
                }
            )
        return results

    def status(self) -> dict[str, Any]:
        """Return current vector index diagnostics."""
        try:
            self.ensure_loaded()
            return {
                "ready": True,
                "index_type": "faiss.IndexFlatIP",
                "embedding_mode": self.embedding_mode,
                "vector_dim": self.manifest.get("vector_dim", 0),
                "chunk_count": len(self.chunks),
                "source_files": self.manifest.get("source_files", []),
                "built_at": self.manifest.get("built_at"),
            }
        except Exception as exc:
            return {"ready": False, "error": str(exc)}


_rag_instance: CivicKnowledgeRAG | None = None


def get_rag() -> CivicKnowledgeRAG:
    global _rag_instance
    if _rag_instance is None:
        _rag_instance = CivicKnowledgeRAG()
        _rag_instance.ensure_loaded()
    return _rag_instance


def reset_rag_for_tests() -> None:
    global _rag_instance
    _rag_instance = None
