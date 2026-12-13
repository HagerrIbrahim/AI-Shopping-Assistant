from abc import ABC, abstractmethod
from typing import Any

import httpx

from app.core.config import Settings
from app.schemas.shopping import RetrievedProduct


class RetrievalServiceError(RuntimeError):
    """Raised when the downstream Retrieval Service cannot be reached or fails."""


class BaseRetrievalClient(ABC):
    """Interface for calling the Retrieval Service from the Chatbot Service."""

    enabled: bool = True

    @abstractmethod
    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> tuple[list[RetrievedProduct], str | None]:
        """Return (products, filter_mode) for the given semantic query and filters."""


class DisabledRetrievalClient(BaseRetrievalClient):
    """No-op client used when RETRIEVAL_SERVICE_URL is not configured."""

    enabled: bool = False

    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> tuple[list[RetrievedProduct], str | None]:
        return [], None


class HttpRetrievalClient(BaseRetrievalClient):
    """Async HTTP client calling services/retrieval-service POST /api/v1/retrieve."""

    enabled: bool = True

    def __init__(self, base_url: str, timeout: float = 30.0):
        cleaned = base_url.rstrip("/")
        self.retrieve_url = (
            cleaned
            if cleaned.endswith("/api/v1/retrieve")
            else f"{cleaned}/api/v1/retrieve"
        )
        self.timeout = timeout

    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> tuple[list[RetrievedProduct], str | None]:
        cleaned_filters = {
            k: v for k, v in (filters or {}).items() if v is not None
        }
        payload: dict[str, Any] = {
            "query": query,
            "top_k": top_k,
            "filters": cleaned_filters,
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(self.retrieve_url, json=payload)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise RetrievalServiceError(
                f"Failed to query Retrieval Service at {self.retrieve_url}: {exc}"
            ) from exc

        data = response.json()
        products = [
            RetrievedProduct.model_validate(item)
            for item in data.get("results", [])
        ]
        filter_mode = data.get("meta", {}).get("filter_mode")
        return products, filter_mode


def create_retrieval_client(settings: Settings) -> BaseRetrievalClient:
    """Create an HTTP retrieval client if RETRIEVAL_SERVICE_URL is set, else disabled."""
    if settings.retrieval_service_url and settings.retrieval_service_url.strip():
        return HttpRetrievalClient(
            base_url=settings.retrieval_service_url,
            timeout=settings.retrieval_timeout,
        )
    return DisabledRetrievalClient()
