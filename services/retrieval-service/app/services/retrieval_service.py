import time
from typing import Any, Literal

from app.integrations.embedder import BaseEmbedder
from app.integrations.qdrant_store import QdrantProductStore
from app.schemas.retrieval import (
    ProductResult,
    RetrievalMeta,
    RetrievalRequest,
    RetrievalResponse,
    SearchFilters,
)
from app.services.text_builder import prepare_product_text


def _has_any_filter(filters: SearchFilters) -> bool:
    return any(
        getattr(filters, field) is not None
        for field in (
            "category",
            "domain",
            "brand",
            "color",
            "size",
            "gender",
            "price_min",
            "price_max",
            "min_rating",
        )
    )


def _has_soft_filters(filters: SearchFilters) -> bool:
    return any(
        getattr(filters, field) is not None
        for field in ("brand", "color", "size", "gender", "min_rating")
    )


class RetrievalService:
    """Coordinates query embedding, Qdrant semantic search with smart filter fallback, and indexing."""

    def __init__(self, embedder: BaseEmbedder, store: QdrantProductStore):
        self.embedder = embedder
        self.store = store

    def index_batch(
        self,
        products: list[dict[str, Any]],
        batch_size: int = 16,
        max_length: int = 512,
    ) -> int:
        """Prepare product texts, generate dense embeddings in batches, and upsert into Qdrant."""
        if not products:
            return 0
        texts = [prepare_product_text(p) for p in products]
        vectors = self.embedder.embed_texts(
            texts=texts,
            batch_size=batch_size,
            max_length=max_length,
        )
        return self.store.upsert_products(products=products, vectors=vectors)

    def retrieve(self, request: RetrievalRequest) -> RetrievalResponse:
        """
        Embed a user query and return the top-k semantically matching products.

        Smart filter fallback ensures users don't hit empty screens when strict
        attributes (e.g. exact color + brand) have 0 matches:
          1. strict: all requested filters (category + color + brand + gender + price)
          2. relaxed_category: keep category + domain + price range only
          3. semantic_fallback: keep price range only (no category lock)
        """
        start = time.perf_counter()
        query_vector = self.embedder.embed_query(request.query)
        filters = request.filters

        filter_mode: Literal[
            "strict",
            "relaxed_category",
            "semantic_fallback",
            "unfiltered",
        ]

        if not _has_any_filter(filters):
            filter_mode = "unfiltered"
            raw_hits = self.store.search(
                query_vector=query_vector,
                limit=request.top_k,
                filters=None,
            )
        else:
            # Tier 1: Strict filters
            filter_mode = "strict"
            raw_hits = self.store.search(
                query_vector=query_vector,
                limit=request.top_k,
                filters=filters,
            )

            # Tier 2: Relax soft attributes (color/brand/gender/size) while keeping category + price
            if not raw_hits and filters.category and _has_soft_filters(filters):
                relaxed = SearchFilters(
                    category=filters.category,
                    domain=filters.domain,
                    price_min=filters.price_min,
                    price_max=filters.price_max,
                )
                raw_hits = self.store.search(
                    query_vector=query_vector,
                    limit=request.top_k,
                    filters=relaxed,
                )
                if raw_hits:
                    filter_mode = "relaxed_category"

            # Tier 3: Pure semantic search with price bounds only (drop category lock)
            if not raw_hits:
                price_only = SearchFilters(
                    price_min=filters.price_min,
                    price_max=filters.price_max,
                )
                raw_hits = self.store.search(
                    query_vector=query_vector,
                    limit=request.top_k,
                    filters=price_only if _has_any_filter(price_only) else None,
                )
                if raw_hits:
                    filter_mode = "semantic_fallback"

        latency_ms = round((time.perf_counter() - start) * 1000, 2)

        results = [ProductResult.model_validate(hit) for hit in raw_hits]
        return RetrievalResponse(
            query=request.query,
            results=results,
            meta=RetrievalMeta(
                collection=self.store.collection_name,
                embedding_model=self.embedder.model_name,
                total_returned=len(results),
                filter_mode=filter_mode,
                latency_ms=latency_ms,
            ),
        )
