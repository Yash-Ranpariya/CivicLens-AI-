"""FastAPI routes for Phase 6 GenAI Civic Assistant, Complaint Writer, RAG & Tracking."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database

from backend.database import get_db
from backend.genai.llm_client import (
    LLMNotConfiguredError,
    LLMProviderError,
    get_llm_client,
)
from backend.genai.rag import get_rag
from backend.genai.tracking import extract_tracking_context
from backend.schemas.genai import (
    ChatMessageRecord,
    ComplaintDraftRequest,
    ComplaintDraftResponse,
    GenAIChatRequest,
    GenAIChatResponse,
    GenAISourceRef,
    GenAIStatusResponse,
)
from backend.security import get_current_user, rate_limit

router = APIRouter(prefix="/api/genai", tags=["GenAI Civic Assistant"])


def _to_source_refs(chunks: list[dict[str, Any]]) -> list[GenAISourceRef]:
    return [
        GenAISourceRef(
            source_file=c["source_file"],
            section_title=c["section_title"],
            score=float(c["score"]),
            excerpt=c["text"][:260],
        )
        for c in chunks
    ]


@router.get("/status", response_model=GenAIStatusResponse)
def genai_status() -> GenAIStatusResponse:
    """Return RAG vector store readiness and LLM provider configuration status (never exposes keys)."""
    rag_info = get_rag().status()
    llm_info = get_llm_client().status()
    return GenAIStatusResponse(
        llm_configured=llm_info["llm_configured"],
        llm_provider=llm_info["llm_provider"],
        llm_model=llm_info["llm_model"],
        status_message=llm_info["status_message"],
        rag_ready=bool(rag_info.get("ready", False)),
        rag_index_type=rag_info.get("index_type"),
        rag_embedding_mode=rag_info.get("embedding_mode"),
        chunk_count=int(rag_info.get("chunk_count", 0)),
        knowledge_sources=rag_info.get("source_files", []),
    )


@router.get("/history", response_model=list[ChatMessageRecord])
def get_chat_history(
    limit: int = 40,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> list[ChatMessageRecord]:
    """Return GenAI conversation history strictly scoped to the authenticated user."""
    docs = list(
        db["genai_messages"]
        .find({"user_id": current_user["_id"]})
        .sort("created_at", DESCENDING)
        .limit(min(max(limit, 1), 100))
    )
    docs.reverse()
    return [
        ChatMessageRecord(
            id=str(d["_id"]),
            role=d["role"],
            content=d["content"],
            language=d.get("language", "en"),
            sources=d.get("sources", []),
            tracked_complaints=d.get("tracked_complaints", []),
            created_at=d["created_at"],
        )
        for d in docs
    ]


@router.delete("/history")
def clear_chat_history(
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    """Clear GenAI conversation history for the authenticated user."""
    res = db["genai_messages"].delete_many({"user_id": current_user["_id"]})
    return {"cleared": res.deleted_count}


@router.post("/chat", response_model=GenAIChatResponse)
def genai_chat(
    payload: GenAIChatRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
    _: None = Depends(rate_limit("genai_chat", max_requests=30, window_seconds=60)),
) -> GenAIChatResponse:
    """Answer civic infrastructure questions using FAISS RAG + privacy-scoped MongoDB tracking."""
    rag = get_rag()
    chunks = rag.retrieve(payload.message, top_k=4)
    tracking = extract_tracking_context(db=db, current_user=current_user, user_message=payload.message)
    sources = _to_source_refs(chunks)

    recent_docs = list(
        db["genai_messages"]
        .find({"user_id": current_user["_id"]})
        .sort("created_at", DESCENDING)
        .limit(6)
    )
    recent_docs.sort(key=lambda d: d["created_at"])
    history = [{"role": d["role"], "content": d["content"]} for d in recent_docs]

    try:
        answer, provider, model = get_llm_client().generate_grounded_answer(
            user_message=payload.message.strip(),
            language=payload.language,
            rag_chunks=chunks,
            tracking_context=tracking,
            history=history,
        )
    except LLMNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except LLMProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    info_available = bool(
        chunks
        or tracking.get("tracked_complaints")
        or tracking.get("privacy_blocked_ids")
        or tracking.get("not_found_ids")
    )
    privacy_blocked = bool(tracking.get("privacy_blocked_ids"))

    now = datetime.now(timezone.utc)
    tracked_cards = tracking.get("tracked_complaints", [])
    source_dicts = [s.model_dump() for s in sources]

    db["genai_messages"].insert_many(
        [
            {
                "user_id": current_user["_id"],
                "role": "user",
                "content": payload.message.strip(),
                "language": payload.language,
                "sources": [],
                "tracked_complaints": [],
                "created_at": now,
            },
            {
                "user_id": current_user["_id"],
                "role": "assistant",
                "content": answer,
                "language": payload.language,
                "sources": source_dicts,
                "tracked_complaints": tracked_cards,
                "created_at": datetime.now(timezone.utc),
            },
        ]
    )

    return GenAIChatResponse(
        answer=answer,
        language=payload.language,
        provider=provider,
        model=model,
        information_available=info_available,
        sources=sources,
        tracked_complaints=tracked_cards,
        privacy_blocked=privacy_blocked,
        created_at=now,
    )


@router.post("/draft-complaint", response_model=ComplaintDraftResponse)
def draft_complaint(
    payload: ComplaintDraftRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    _: None = Depends(rate_limit("genai_draft", max_requests=20, window_seconds=60)),
) -> ComplaintDraftResponse:
    """Convert informal citizen descriptions (en/gu/hi) into structured complaints via real LLM + RAG."""
    rag = get_rag()
    query = f"{payload.category_hint or ''} {payload.raw_description}"
    chunks = rag.retrieve(query, top_k=3)
    sources = _to_source_refs(chunks)

    try:
        draft, provider, model = get_llm_client().draft_structured_complaint(
            raw_description=payload.raw_description.strip(),
            language=payload.language,
            location_hint=payload.location_hint,
            category_hint=payload.category_hint,
            rag_chunks=chunks,
        )
    except LLMNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except LLMProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return ComplaintDraftResponse(
        title=draft["title"],
        description=draft["description"],
        category=draft["category"],
        location_hint=draft["location_hint"],
        evidence_tips=draft["evidence_tips"],
        language=payload.language,
        provider=provider,
        model=model,
        sources=sources,
    )
