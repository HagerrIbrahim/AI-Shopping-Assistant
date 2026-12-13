from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.integrations.model_adapters import (
    LLMConnectionError,
    LLMResponseError,
    LLMTimeoutError,
)
from app.integrations.retrieval_client import RetrievalServiceError
from app.schemas.shopping import ChatRequest, ChatResponse
from app.services.chatbot_service import ChatbotService

router = APIRouter(prefix="/api/v1", tags=["chat"])


def get_chatbot_service(request: Request) -> ChatbotService:
    """Resolve the active ChatbotService from FastAPI application state."""
    return request.app.state.chatbot_service


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Parse a customer shopping message into a structured shopping request",
)
async def chat(
    payload: ChatRequest,
    service: ChatbotService = Depends(get_chatbot_service),
) -> ChatResponse:
    try:
        return await service.handle_chat(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except LLMTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(exc),
        ) from exc
    except LLMConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except RetrievalServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except LLMResponseError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
