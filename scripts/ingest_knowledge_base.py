"""Ingest verified CivicLens municipal markdown documents into the persistent FAISS RAG index."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.genai.rag import CivicKnowledgeRAG  # noqa: E402


def main() -> None:
    rag = CivicKnowledgeRAG()
    manifest = rag.build_index()
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
