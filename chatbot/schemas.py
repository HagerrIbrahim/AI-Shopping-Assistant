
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


"""
example of a JSON object :
{
  "category": "handbag",
  "search_query": "black handbag for university",
  "filters": {
    "color": "black",
    "brand": null,
    "size": null,
    "gender": null,
    "occasion": "university"
  },
  "budget": {
    "min": null,
    "max": 1500,
    "currency": "EGP"
  },
  "language": "en"
}

"""