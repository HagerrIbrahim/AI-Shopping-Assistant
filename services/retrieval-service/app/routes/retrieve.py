from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.schemas.retrieval import RetrievalRequest, RetrievalResponse
from app.services.retrieval_service import RetrievalService

router = APIRouter(prefix="/api/v1", tags=["retrieval"])


def get_retrieval_service(request: Request) -> RetrievalService:
    """Resolve the active RetrievalService from FastAPI application state."""
    return request.app.state.retrieval_service


@router.post(
    "/retrieve",
    response_model=RetrievalResponse,
    summary="Search products semantically using dense embeddings and optional filters",
)
def retrieve_products(
    payload: RetrievalRequest,
    service: RetrievalService = Depends(get_retrieval_service),
) -> RetrievalResponse:
    try:
        return service.retrieve(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Retrieval failed: {exc}",
        ) from exc
