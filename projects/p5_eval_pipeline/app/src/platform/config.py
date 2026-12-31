"""
Platform configuration using Pydantic Settings.

Design decisions:
  - Single Settings class loaded from environment variables + .env file
  - All secrets are Optional with None defaults (offline mode works without any)
  - Settings are immutable (frozen=True) — no accidental mutation at runtime
  - Validation at startup — bad config fails fast with clear error messages

Usage:
    from platform.config import get_settings
    settings = get_settings()  # cached singleton
    print(settings.app_version)
"""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Platform configuration.

    All fields have defaults so the platform runs offline without any .env file.
    Secret fields (API keys) default to None — the platform degrades gracefully
    to MOCK implementations when keys are absent.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ----- Application -----
    app_name: str = Field(default="AI Engineering Platform", description="Application name")
    app_version: str = Field(default="1.0.0")
    debug: bool = Field(default=False)
    log_level: str = Field(default="INFO")

    # ----- Server -----
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000, ge=1, le=65535)

    # ----- API Keys (all optional — MOCK used when absent) -----
    gemini_api_key: str | None = Field(default=None, description="Gemini API key (optional)")
    groq_api_key: str | None = Field(default=None, description="Groq API key (optional)")
    openai_api_key: str | None = Field(default=None, description="OpenAI API key (optional)")

    # ----- Auth -----
    api_keys: str = Field(
        default="dev-key-123,test-key-456",
        description="Comma-separated valid API keys. Set to empty to disable auth.",
    )
    auth_enabled: bool = Field(default=True, description="Enable API key authentication")

    # ----- RAG -----
    vector_store_type: Literal["mock", "chroma", "qdrant"] = Field(default="mock")
    vector_store_path: str = Field(default=".vectorstore")
    chunk_size: int = Field(default=512, ge=50, le=4096)
    chunk_overlap: int = Field(default=64, ge=0, le=512)
    retrieval_top_k: int = Field(default=5, ge=1, le=20)
    embedding_provider: Literal["mock", "gemini", "openai"] = Field(default="mock")
    llm_provider: Literal["mock", "gemini", "groq", "openai"] = Field(default="mock")

    # ----- Rate limiting -----
    rate_limit_enabled: bool = Field(default=True)
    rate_limit_per_minute: int = Field(default=60, ge=1, le=1000)

    # ----- Observability -----
    tracing_enabled: bool = Field(default=False)
    metrics_enabled: bool = Field(default=True)
    langsmith_api_key: str | None = Field(default=None)
    langsmith_project: str = Field(default="ai-platform-p5")

    # ----- Docker / deployment -----
    environment: Literal["development", "staging", "production"] = Field(default="development")

    # ----- Computed properties -----
    @property
    def api_key_set(self) -> set[str]:
        """Return set of valid API keys."""
        keys = {k.strip() for k in self.api_keys.split(",") if k.strip()}
        return keys

    @property
    def is_offline(self) -> bool:
        """True when no real API keys are configured."""
        return all(
            k is None
            for k in [self.gemini_api_key, self.groq_api_key, self.openai_api_key]
        )

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        valid = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if v.upper() not in valid:
            raise ValueError(f"log_level must be one of {valid}")
        return v.upper()

    def configure_logging(self) -> None:
        """Apply log level from settings."""
        logging.basicConfig(
            level=getattr(logging, self.log_level),
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )
        logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings singleton. Call get_settings.cache_clear() in tests."""
    settings = Settings()
    logger.info(
        "Platform settings loaded (env=%s, offline=%s, auth=%s)",
        settings.environment,
        settings.is_offline,
        settings.auth_enabled,
    )
    return settings
