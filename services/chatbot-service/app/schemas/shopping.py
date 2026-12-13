from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ProductFilters(BaseModel):
    """Optional attributes used to filter matching products."""

    model_config = ConfigDict(extra="forbid")

    color: str | None = None
    brand: str | None = None
    size: str | None = None
    gender: str | None = None
    occasion: str | None = None


class Budget(BaseModel):
    """Customer's requested price range."""

    model_config = ConfigDict(extra="forbid")

    min: float | None = Field(default=None, ge=0)
    max: float | None = Field(default=None, ge=0)
    currency: str = "EGP"

    @model_validator(mode="after")
    def validate_price_range(self) -> "Budget":
        """Ensure the minimum price does not exceed the maximum."""
        if (
            self.min is not None
            and self.max is not None
            and self.min > self.max
        ):
            raise ValueError(
                "Minimum budget cannot be greater than maximum budget."
            )
        return self


class CategoryRecommendation(BaseModel):
    """A recommended product category for an occasion with practical reasoning."""

    model_config = ConfigDict(extra="forbid")

    category: str
    reason: str
    keywords: list[str] = Field(default_factory=list)


class ShoppingRequest(BaseModel):
    """Structured representation of a customer's shopping request."""

    model_config = ConfigDict(extra="forbid")

    # Request classification
    request_type: Literal["specific_product", "occasion_based"] = "specific_product"

    # Specific product fields (backward-compatible)
    category: str | None = None
    search_query: str | None = None

    # Occasion-based fields
    occasion: str | None = None
    categories: list[CategoryRecommendation] = Field(default_factory=list)
    already_owned_items: list[str] = Field(default_factory=list)

    # Ambiguity handling
    clarifying_question: str | None = None

    # Shared constraints
    filters: ProductFilters = Field(default_factory=ProductFilters)
    budget: Budget = Field(default_factory=Budget)
    language: Literal["en", "ar", "mixed"] = "en"


class RetrievedProduct(BaseModel):
    """Product returned by the Retrieval Service."""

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


class CategoryPlan(BaseModel):
    """Retrieved products for a single recommended occasion category."""

    category: str
    reason: str
    keywords: list[str] = Field(default_factory=list)
    filter_mode: str | None = None
    products: list[RetrievedProduct] = Field(default_factory=list)


class ChatRequest(BaseModel):
    """HTTP request payload accepted by the Chatbot Service."""

    message: str = Field(
        ...,
        min_length=1,
        description="Customer shopping message in English, Arabic, or mixed.",
    )
    session_id: str | None = Field(
        default=None,
        description="Optional conversation session identifier for multi-turn tracking.",
    )

    @field_validator("message")
    @classmethod
    def validate_non_blank_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Customer message cannot be empty or whitespace only.")
        return cleaned


class ResponseMeta(BaseModel):
    """Metadata about the LLM inference and retrieval calls."""

    provider: str
    model: str
    latency_ms: float = Field(ge=0)
    retrieval_enabled: bool = False
    filter_mode: str | None = None


class ChatResponse(BaseModel):
    """HTTP response payload returned by the Chatbot Service."""

    status: Literal["ready", "clarification_needed"]
    session_id: str | None = None
    parsed_request: ShoppingRequest
    clarifying_question: str | None = None
    products: list[RetrievedProduct] = Field(default_factory=list)
    category_plans: list[CategoryPlan] = Field(default_factory=list)
    estimated_total: float | None = None
    within_budget: bool | None = None
    meta: ResponseMeta


class HealthResponse(BaseModel):
    """Health check response payload."""

    status: Literal["ok"] = "ok"
    service: str
    version: str
    llm_provider: str
    llm_model: str
    retrieval_connected: bool = False
