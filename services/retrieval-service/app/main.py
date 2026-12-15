import sys
from pathlib import Path

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import Settings, get_settings
from app.integrations.embedder import BaseEmbedder, create_embedder
from app.integrations.qdrant_store import QdrantProductStore
from app.routes.retrieve import router as retrieve_router
from app.schemas.retrieval import HealthResponse
from app.services.retrieval_service import RetrievalService


def create_app(
    settings: Settings | None = None,
    embedder: BaseEmbedder | None = None,
    store: QdrantProductStore | None = None,
) -> FastAPI:
    """Create and configure the standalone Retrieval Service FastAPI application."""
    cfg = settings or get_settings()
    active_embedder = embedder or create_embedder(cfg)
    active_store = store or QdrantProductStore(cfg)

    application = FastAPI(
        title="Savi Retrieval Service",
        version=cfg.service_version,
        description="Semantic product indexing and vector retrieval microservice (BGE-M3 + Qdrant).",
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
    application.state.retrieval_service = RetrievalService(
        embedder=active_embedder,
        store=active_store,
    )

    application.include_router(retrieve_router)

    @application.get("/health", response_model=HealthResponse, tags=["health"])
    def health_check() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service=cfg.service_name,
            version=cfg.service_version,
            embedding_provider=active_embedder.provider,
            embedding_model=active_embedder.model_name,
            qdrant_mode=cfg.qdrant_mode,
            qdrant_collection=active_store.collection_name,
            indexed_points=active_store.count_points(),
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
