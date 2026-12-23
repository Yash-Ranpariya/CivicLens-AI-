"""Pydantic schemas for Phase 6 GenAI Assistant, AI Complaint Writer, and RAG."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from backend.schemas.complaints import ComplaintCategory, ComplaintStatus, PriorityLevel

AssistantLanguage = Literal["en", "gu", "hi"]


class GenAISourceRef(BaseModel):
    source_file: str
    section_title: str
    score: float
    excerpt: str


class TrackedComplaintCard(BaseModel):
    id: str
    title: str
    category: ComplaintCategory
    status: ComplaintStatus
    priority: PriorityLevel
    ward: str | None = None
    city: str = "Pune"
    resolution_note: str | None = None
    officially_resolved: bool = False
    updated_at: str | None = None


class GenAIChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    language: AssistantLanguage = "en"


class GenAIChatResponse(BaseModel):
    answer: str
    language: AssistantLanguage
    provider: str
    model: str
    information_available: bool
    sources: list[GenAISourceRef] = Field(default_factory=list)
    tracked_complaints: list[TrackedComplaintCard] = Field(default_factory=list)
    privacy_blocked: bool = False
    created_at: datetime


class ComplaintDraftRequest(BaseModel):
    raw_description: str = Field(min_length=5, max_length=2000)
    language: AssistantLanguage = "en"
    location_hint: str | None = Field(default=None, max_length=200)
    category_hint: ComplaintCategory | None = None


class ComplaintDraftResponse(BaseModel):
    title: str
    description: str
    category: ComplaintCategory
    location_hint: str | None = None
    evidence_tips: list[str] = Field(default_factory=list)
    language: AssistantLanguage
    provider: str
    model: str
    sources: list[GenAISourceRef] = Field(default_factory=list)


class ChatMessageRecord(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    content: str
    language: AssistantLanguage
    sources: list[GenAISourceRef] = Field(default_factory=list)
    tracked_complaints: list[TrackedComplaintCard] = Field(default_factory=list)
    created_at: datetime


class GenAIStatusResponse(BaseModel):
    llm_configured: bool
    llm_provider: str | None = None
    llm_model: str | None = None
    status_message: str
    rag_ready: bool
    rag_index_type: str | None = None
    rag_embedding_mode: str | None = None
    chunk_count: int = 0
    knowledge_sources: list[str] = Field(default_factory=list)
