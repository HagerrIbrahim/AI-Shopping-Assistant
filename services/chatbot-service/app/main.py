import sys
from pathlib import Path

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import Settings, get_settings
from app.integrations.model_adapters import BaseModelAdapter, create_model_adapter
from app.integrations.retrieval_client import (
    BaseRetrievalClient,
    create_retrieval_client,
)
from app.routes.chat import router as chat_router
from app.routes.ui import router as ui_router
from app.schemas.shopping import HealthResponse
from app.services.chatbot_service import ChatbotService


def create_app(
    settings: Settings | None = None,
    adapter: BaseModelAdapter | None = None,
    retrieval_client: BaseRetrievalClient | None = None,
) -> FastAPI:
    """Create and configure the standalone Chatbot Service FastAPI application."""
    cfg = settings or get_settings()
    model_adapter = adapter or create_model_adapter(cfg)
    active_retrieval_client = retrieval_client or create_retrieval_client(cfg)

    application = FastAPI(
        title="Savi Chatbot Service",
        version=cfg.service_version,
        description="Conversational request-understanding and shopping orchestration microservice.",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.state.settings = cfg
    application.state.model_adapter = model_adapter
    application.state.retrieval_client = active_retrieval_client
    application.state.chatbot_service = ChatbotService(
        adapter=model_adapter,
        retrieval_client=active_retrieval_client,
        max_retries=cfg.llm_max_retries,
        retrieval_top_k=cfg.retrieval_top_k,
        retrieval_per_category_limit=cfg.retrieval_per_category_limit,
    )

    application.include_router(ui_router)
    application.include_router(chat_router)

    @application.get("/health", response_model=HealthResponse, tags=["health"])
    async def health_check() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service=cfg.service_name,
            version=cfg.service_version,
            llm_provider=model_adapter.provider,
            llm_model=model_adapter.model_name,
            retrieval_connected=active_retrieval_client.enabled,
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
