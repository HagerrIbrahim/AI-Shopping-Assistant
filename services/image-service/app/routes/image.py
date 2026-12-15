from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status

from app.integrations.image_downloader import ImageDownloadError
from app.schemas.image import ImageSearchByUrlRequest, ImageSearchResponse
from app.services.image_service import ImageRetrievalService

router = APIRouter(prefix="/api/v1/image", tags=["image-retrieval"])


def get_image_service(request: Request) -> ImageRetrievalService:
    return request.app.state.image_service


@router.post(
    "/search/upload",
    response_model=ImageSearchResponse,
    summary="Upload an image and retrieve the top-k visually similar products",
)
async def search_by_upload(
    file: UploadFile = File(...),
    top_k: int = Query(default=5, ge=1, le=50),
    service: ImageRetrievalService = Depends(get_image_service),
) -> ImageSearchResponse:
    raw = await file.read()
    if not raw:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Uploaded image file is empty.",
        )
    try:
        return service.search_by_image_bytes(raw_bytes=raw, top_k=top_k)
    except ImageDownloadError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.post(
    "/search/url",
    response_model=ImageSearchResponse,
    summary="Search visually similar products by image URL",
)
def search_by_url(
    payload: ImageSearchByUrlRequest,
    service: ImageRetrievalService = Depends(get_image_service),
) -> ImageSearchResponse:
    try:
        return service.search_by_image_url(
            image_url=payload.image_url,
            top_k=payload.top_k,
            filters=payload.filters,
        )
    except ImageDownloadError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.get(
    "/similar/{product_id}",
    response_model=ImageSearchResponse,
    summary="Retrieve top-k visually similar products for an already-indexed product_id",
)
def search_similar_product(
    product_id: int,
    top_k: int = Query(default=5, ge=1, le=50),
    service: ImageRetrievalService = Depends(get_image_service),
) -> ImageSearchResponse:
    try:
        return service.search_similar_to_product(product_id=product_id, top_k=top_k)
    except KeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
