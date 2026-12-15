from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

SERVICE_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = SERVICE_ROOT.parents[1]
DEFAULT_SHARED_QDRANT_PATH = REPO_ROOT / "services" / "retrieval-service" / "qdrant_data"


class Settings(BaseSettings):
    """Configuration for the Image Service (CLIP + shared Qdrant instance)."""

    model_config = SettingsConfigDict(
        env_file=(str(REPO_ROOT / ".env"), str(SERVICE_ROOT / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Service metadata & server settings
    service_name: str = "image-service"
    service_version: str = "0.1.0"
    host: str = "0.0.0.0"
    port: int = 8003
    debug: bool = False
    cors_origins: list[str] = ["*"]

    # PostgreSQL configuration (read-only)
    db_name: str = "savi_db"
    db_user: str = "postgres"
    db_password: str = ""
    db_host: str = "localhost"
    db_port: int = 5432

    # CLIP image embedding configuration
    clip_provider: Literal["clip", "mock"] = "clip"
    clip_model_name: str = "openai/clip-vit-base-patch32"
    clip_dim: int = 512
    clip_batch_size: int = 32
    clip_device: str = "auto"

    # Image download & retry configuration
    image_download_timeout: float = 12.0
    image_download_retries: int = 3
    image_download_workers: int = 12

    # Reuse the existing Qdrant instance, with a separate collection `products_image`
    qdrant_mode: Literal["local", "remote", "memory"] = "local"
    qdrant_path: str = str(DEFAULT_SHARED_QDRANT_PATH)
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""
    qdrant_image_collection: str = "products_image"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
