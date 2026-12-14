from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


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
    def validate_price_range(self):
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
    """A product category recommended for an occasion or shopping goal."""

    model_config = ConfigDict(extra="forbid")

    category: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    keywords: list[str] = Field(default_factory=list)


class ShoppingRequest(BaseModel):
    """Structured representation of a customer's shopping request."""

    model_config = ConfigDict(extra="forbid")

    request_type: Literal["specific_product", "occasion_based"]

    # Used for specific-product requests; null for occasion-based requests.
    category: str | None = None
    search_query: str | None = None

    # Used for occasion-based requests.
    occasion: str | None = None
    categories: list[CategoryRecommendation] = Field(default_factory=list)

    # Items the customer already owns and should not be recommended again.
    already_owned_items: list[str] = Field(default_factory=list)

    # Populated only when the request is too vague to understand.
    clarifying_question: str | None = None

    filters: ProductFilters = Field(default_factory=ProductFilters)
    budget: Budget = Field(default_factory=Budget)

    language: Literal["en", "ar", "mixed"] = "en"
