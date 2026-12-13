from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

SERVICE_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = SERVICE_ROOT.parents[1]


class Settings(BaseSettings):
    """Configuration for the Retrieval Service (PostgreSQL, BGE-M3, Qdrant)."""

    model_config = SettingsConfigDict(
        env_file=(str(REPO_ROOT / ".env"), str(SERVICE_ROOT / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Service metadata & server settings
    service_name: str = "retrieval-service"
    service_version: str = "0.1.0"
    host: str = "0.0.0.0"
    port: int = 8002
    debug: bool = False
    cors_origins: list[str] = ["*"]

    # PostgreSQL configuration
    db_name: str = "savi_db"
    db_user: str = "postgres"
    db_password: str = ""
    db_host: str = "localhost"
    db_port: int = 5432

    # Embedding configuration:
    # - "hf_api": Hugging Face Inference API (BAAI/bge-m3, ~0 MB local RAM)
    # - "openai_compatible": DeepInfra / Together / SiliconFlow / Ollama /v1/embeddings
    # - "bge_m3": Local FlagEmbedding PyTorch (recommended on GPU / >=16 GB RAM)
    # - "mock": Deterministic local mock for fast unit tests
    embedding_provider: Literal["bge_m3", "hf_api", "openai_compatible", "mock"] = "hf_api"
    embedding_model: str = "BAAI/bge-m3"
    embedding_api_url: str = ""
    embedding_api_key: str = ""
    hf_token: str = ""
    embedding_timeout: float = 60.0
    embedding_use_fp16: bool = False
    embedding_dim: int = 1024
    embedding_batch_size: int = 16
    embedding_max_length: int = 512

    # Qdrant configuration ("local" disk, "remote" Qdrant Cloud/Docker, or "memory")
    qdrant_mode: Literal["local", "remote", "memory"] = "local"
    qdrant_path: str = str(SERVICE_ROOT / "qdrant_data")
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""
    qdrant_collection: str = "products_text"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
