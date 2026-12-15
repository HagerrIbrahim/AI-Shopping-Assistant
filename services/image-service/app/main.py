import sys
from pathlib import Path

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import Settings, get_settings
from app.integrations.clip_embedder import BaseImageEmbedder, create_image_embedder
from app.integrations.image_downloader import ImageDownloader
from app.integrations.qdrant_image_store import QdrantImageStore
from app.routes.image import router as image_router
from app.schemas.image import ImageHealthResponse
from app.services.image_service import ImageRetrievalService


def create_app(
    settings: Settings | None = None,
    embedder: BaseImageEmbedder | None = None,
    store: QdrantImageStore | None = None,
    downloader: ImageDownloader | None = None,
) -> FastAPI:
    """Create and configure the standalone Image Service FastAPI application."""
    cfg = settings or get_settings()
    active_embedder = embedder or create_image_embedder(cfg)
    active_store = store or QdrantImageStore(cfg)
    active_downloader = downloader or ImageDownloader(
        timeout=cfg.image_download_timeout,
        max_retries=cfg.image_download_retries,
        max_workers=cfg.image_download_workers,
    )

    application = FastAPI(
        title="Savi Image Service",
        version=cfg.service_version,
        description="CLIP image embedding and visual product similarity microservice (products_image).",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.state.settings = cfg
    application.state.embedder = active_embedder
    application.state.store = active_store
    application.state.image_service = ImageRetrievalService(
        embedder=active_embedder,
        store=active_store,
        downloader=active_downloader,
    )

    application.include_router(image_router)

    @application.get("/health", response_model=ImageHealthResponse, tags=["health"])
    def health_check() -> ImageHealthResponse:
        return ImageHealthResponse(
            status="ok",
            service=cfg.service_name,
            version=cfg.service_version,
            clip_provider=active_embedder.provider,
            clip_model=active_embedder.model_name,
            qdrant_mode=cfg.qdrant_mode,
            qdrant_image_collection=active_store.collection_name,
            indexed_image_points=active_store.count_points(),
        )

    return application


app = create_app()


if __name__ == "__main__":
    current_settings = get_settings()
    uvicorn.run(
        app,
        host=current_settings.host,
        port=current_settings.port,
    )
