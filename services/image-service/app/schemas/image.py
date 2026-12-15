from typing import Literal

from pydantic import BaseModel, Field


class ImageSearchFilters(BaseModel):
    """Optional structured filters applied in Qdrant alongside CLIP cosine similarity."""

    category: str | None = None
    domain: str | None = None
    brand: str | None = None
    color: str | None = None
    size: str | None = None
    gender: str | None = None
    price_min: float | None = Field(default=None, ge=0)
    price_max: float | None = Field(default=None, ge=0)
    min_rating: float | None = Field(default=None, ge=0, le=5)


class ImageSearchByUrlRequest(BaseModel):
    """Search visually similar products using an image URL."""

    image_url: str = Field(..., min_length=5)
    top_k: int = Field(default=5, ge=1, le=50)
    filters: ImageSearchFilters = Field(default_factory=ImageSearchFilters)


class ImageProductResult(BaseModel):
    """Retrieved product from the products_image Qdrant collection."""

    product_id: int
    score: float
    title: str
    domain: str | None = None
    category: str | None = None
    subcategory: str | None = None
    categories: list[str] = Field(default_factory=list)
    brand: str | None = None
    description: str | None = None
    price: float | None = None
    currency: str | None = None
    rating: float | None = None
    rating_count: int = 0
    image_url: str | None = None
    colors: list[str] = Field(default_factory=list)
    sizes: list[str] = Field(default_factory=list)
    gender: str | None = None
    style: str | None = None
    material: str | None = None


class ImageSearchMeta(BaseModel):
    """Metadata about a CLIP image similarity search."""

    collection: str
    clip_model: str
    total_returned: int
    latency_ms: float = Field(ge=0)


class ImageSearchResponse(BaseModel):
    """Response returned by visual search endpoints."""

    results: list[ImageProductResult]
    meta: ImageSearchMeta


class IndexingReport(BaseModel):
    """Summary report for a batch image indexing run."""

    total_seen: int = 0
    successful: int = 0
    skipped_existing: int = 0
    skipped_missing_url: int = 0
    failed: int = 0
    failed_items: list[dict[str, str | int]] = Field(default_factory=list)
    elapsed_seconds: float = 0.0
    total_points_in_collection: int = 0


class ImageHealthResponse(BaseModel):
    """Health check payload for the Image Service."""

    status: Literal["ok"] = "ok"
    service: str
    version: str
    clip_provider: str
    clip_model: str
    qdrant_mode: str
    qdrant_image_collection: str
    indexed_image_points: int
