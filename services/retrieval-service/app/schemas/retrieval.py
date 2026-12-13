from typing import Literal

from pydantic import BaseModel, Field, field_validator


class SearchFilters(BaseModel):
    """Optional structured filters applied in Qdrant alongside semantic similarity."""

    category: str | None = None
    domain: str | None = None
    brand: str | None = None
    color: str | None = None
    size: str | None = None
    gender: str | None = None
    price_min: float | None = Field(default=None, ge=0)
    price_max: float | None = Field(default=None, ge=0)
    min_rating: float | None = Field(default=None, ge=0, le=5)


class RetrievalRequest(BaseModel):
    """Semantic product search request payload."""

    query: str = Field(
        ...,
        min_length=1,
        description="Search query in English, Arabic, Egyptian Arabic, or mixed.",
    )
    top_k: int = Field(default=10, ge=1, le=100)
    filters: SearchFilters = Field(default_factory=SearchFilters)

    @field_validator("query")
    @classmethod
    def validate_non_blank_query(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Search query cannot be empty or whitespace only.")
        return cleaned


class ProductResult(BaseModel):
    """Single retrieved product with similarity score and structured payload."""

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


class RetrievalMeta(BaseModel):
    """Metadata about the retrieval operation."""

    collection: str
    embedding_model: str
    total_returned: int
    filter_mode: Literal[
        "strict",
        "relaxed_category",
        "semantic_fallback",
        "unfiltered",
    ] = "unfiltered"
    latency_ms: float = Field(ge=0)


class RetrievalResponse(BaseModel):
    """Response returned by POST /api/v1/retrieve."""

    query: str
    results: list[ProductResult]
    meta: RetrievalMeta


class HealthResponse(BaseModel):
    """Health check response for the Retrieval Service."""

    status: Literal["ok"] = "ok"
    service: str
    version: str
    embedding_provider: str
    embedding_model: str
    qdrant_mode: str
    qdrant_collection: str
    indexed_points: int
