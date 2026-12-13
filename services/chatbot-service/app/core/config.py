from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

SERVICE_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = SERVICE_ROOT.parents[1]


class Settings(BaseSettings):
    """Configuration for the Chatbot Service, loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=(str(REPO_ROOT / ".env"), str(SERVICE_ROOT / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Service metadata & server settings
    service_name: str = "chatbot-service"
    service_version: str = "0.1.0"
    host: str = "0.0.0.0"
    port: int = 8001
    debug: bool = False
    cors_origins: list[str] = ["*"]

    # LLM / Qwen provider settings (swap provider/model via .env with zero code changes)
    llm_provider: Literal["mock", "ollama", "openai_compatible", "groq"] = "mock"
    llm_model: str = "qwen3"
    llm_base_url: str = "http://localhost:11434"
    llm_api_key: str = ""
    llm_temperature: float = 0.0
    llm_timeout: float = 120.0
    llm_enable_thinking: bool = False
    llm_use_structured_schema: bool = True
    llm_max_retries: int = 1

    # Downstream Retrieval Service settings (e.g. http://127.0.0.1:8002)
    retrieval_service_url: str | None = None
    retrieval_timeout: float = 30.0
    retrieval_top_k: int = 5
    retrieval_per_category_limit: int = 3


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
