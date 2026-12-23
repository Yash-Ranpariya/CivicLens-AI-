"""Centralized environment-driven configuration for CivicLens AI backend."""

from __future__ import annotations

import secrets
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "CivicLens AI Backend"
    app_version: str = "1.0.0"
    environment: str = Field(default="development", alias="ENVIRONMENT")

    # MongoDB
    mongo_uri: str = Field(default="mongodb://127.0.0.1:27017", alias="MONGO_URI")
    mongo_db_name: str = Field(default="civiclens_ai", alias="MONGO_DB_NAME")

    # JWT Security (never hardcode production secrets)
    jwt_secret_key: str = Field(default="", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(
        default=60 * 24, alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES"
    )
    admin_invite_code: str = Field(default="", alias="ADMIN_INVITE_CODE")

    # Upload constraints
    upload_dir: Path = Field(default=PROJECT_ROOT / "uploads" / "complaints", alias="UPLOAD_DIR")
    max_upload_mb: int = Field(default=10, alias="MAX_UPLOAD_MB")
    allowed_image_extensions: tuple[str, ...] = (".jpg", ".jpeg", ".png", ".webp")

    # AI Models
    pothole_model_path: Path = Field(
        default=PROJECT_ROOT / "models" / "pothole" / "best.pt",
        alias="POTHOLE_MODEL_PATH",
    )
    garbage_model_path: Path = Field(
        default=PROJECT_ROOT / "models" / "garbage" / "best.pt",
        alias="GARBAGE_MODEL_PATH",
    )
    water_leakage_model_path: Path = Field(
        default=PROJECT_ROOT / "models" / "water_leakage" / "best.pt",
        alias="WATER_LEAKAGE_MODEL_PATH",
    )
    priority_model_path: Path = Field(
        default=PROJECT_ROOT / "models" / "priority" / "model.joblib",
        alias="PRIORITY_MODEL_PATH",
    )
    ai_default_conf: float = Field(default=0.25, alias="AI_DEFAULT_CONF")
    ai_default_iou: float = Field(default=0.45, alias="AI_DEFAULT_IOU")

    # GenAI Assistant & RAG (Phase 6)
    llm_provider: str = Field(default="auto", alias="LLM_PROVIDER")
    llm_model: str = Field(default="", alias="LLM_MODEL")
    llm_base_url: str = Field(default="", alias="LLM_BASE_URL")
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    google_api_key: str = Field(default="", alias="GOOGLE_API_KEY")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    llm_api_key: str = Field(default="", alias="LLM_API_KEY")
    rag_embedding_provider: str = Field(default="auto", alias="RAG_EMBEDDING_PROVIDER")
    knowledge_base_dir: Path = Field(
        default=PROJECT_ROOT / "knowledge_base",
        alias="KNOWLEDGE_BASE_DIR",
    )
    rag_index_dir: Path = Field(
        default=PROJECT_ROOT / "data" / "rag_index",
        alias="RAG_INDEX_DIR",
    )

    # CORS
    cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173",
        alias="CORS_ORIGINS",
    )

    # Distributed Rate Limiting (Redis with safe fallback)
    redis_url: str = Field(default="", alias="REDIS_URL")
    rate_limit_enabled: bool = Field(default=True, alias="RATE_LIMIT_ENABLED")
    rate_limit_fail_open: bool = Field(default=True, alias="RATE_LIMIT_FAIL_OPEN")

    def resolved_jwt_secret(self) -> str:
        """Return configured JWT secret or raise in production if unset."""
        if self.jwt_secret_key.strip():
            return self.jwt_secret_key.strip()
        if self.environment.lower() == "production":
            raise RuntimeError("JWT_SECRET_KEY must be set in production environment.")
        # Ephemeral per-process fallback for local dev only (never hardcoded)
        ephemeral = getattr(self, "_ephemeral_jwt_secret", None)
        if not ephemeral:
            ephemeral = secrets.token_urlsafe(48)
            object.__setattr__(self, "_ephemeral_jwt_secret", ephemeral)
        return ephemeral

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
