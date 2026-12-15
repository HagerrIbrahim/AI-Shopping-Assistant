from __future__ import annotations

import time
from collections.abc import Iterable
from typing import Any

from PIL import Image

from app.integrations.clip_embedder import BaseImageEmbedder
from app.integrations.image_downloader import ImageDownloader
from app.integrations.qdrant_image_store import QdrantImageStore
from app.schemas.image import (
    ImageProductResult,
    ImageSearchFilters,
    ImageSearchMeta,
    ImageSearchResponse,
    IndexingReport,
)


class ImageRetrievalService:
    """Orchestrates resumable CLIP image indexing and visual similarity search."""

    def __init__(
        self,
        embedder: BaseImageEmbedder,
        store: QdrantImageStore,
        downloader: ImageDownloader | None = None,
    ):
        self.embedder = embedder
        self.store = store
        self.downloader = downloader or ImageDownloader()

    def index_batches(
        self,
        product_batches: Iterable[list[dict[str, Any]]],
        embed_batch_size: int = 32,
        resume: bool = True,
        on_batch_done: Any = None,
    ) -> IndexingReport:
        """
        Download, preprocess, embed with CLIP, and upsert batches into `products_image`.
        Supports resume (skips already-indexed IDs) and gracefully handles missing/broken URLs.
        """
        started = time.perf_counter()
        self.store.ensure_collection()

        report = IndexingReport()

        for batch_num, batch in enumerate(product_batches, start=1):
            if not batch:
                continue
            report.total_seen += len(batch)

            existing_ids: set[int] = set()
            if resume:
                existing_ids = self.store.get_existing_ids([int(p["product_id"]) for p in batch])

            to_download: list[dict[str, Any]] = []
            for product in batch:
                pid = int(product["product_id"])
                if pid in existing_ids:
                    report.skipped_existing += 1
                    continue
                url = product.get("image_url")
                if not url or not isinstance(url, str) or not url.strip():
                    report.skipped_missing_url += 1
                    continue
                to_download.append(product)

            if to_download:
                succeeded_pairs, failed_items = self.downloader.download_batch(to_download)
                report.failed += len(failed_items)
                report.failed_items.extend(failed_items)

                if succeeded_pairs:
                    valid_products = [p for p, _ in succeeded_pairs]
                    valid_images = [img for _, img in succeeded_pairs]
                    vectors = self.embedder.embed_images(
                        valid_images,
                        batch_size=embed_batch_size,
                    )
                    upserted = self.store.upsert_products(
                        products=valid_products,
                        vectors=vectors,
                    )
                    report.successful += upserted

            if on_batch_done is not None:
                on_batch_done(batch_num, report)

        report.elapsed_seconds = round(time.perf_counter() - started, 2)
        report.total_points_in_collection = self.store.count_points()
        return report

    def search_by_pil_image(
        self,
        image: Image.Image,
        top_k: int = 5,
        filters: ImageSearchFilters | None = None,
    ) -> ImageSearchResponse:
        start = time.perf_counter()
        query_vector = self.embedder.embed_image(image)
        raw_hits = self.store.search(
            query_vector=query_vector,
            limit=top_k,
            filters=filters,
        )
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        results = [ImageProductResult.model_validate(hit) for hit in raw_hits]
        return ImageSearchResponse(
            results=results,
            meta=ImageSearchMeta(
                collection=self.store.collection_name,
                clip_model=self.embedder.model_name,
                total_returned=len(results),
                latency_ms=latency_ms,
            ),
        )

    def search_by_image_bytes(
        self,
        raw_bytes: bytes,
        top_k: int = 5,
        filters: ImageSearchFilters | None = None,
    ) -> ImageSearchResponse:
        image = self.downloader.decode_bytes(raw_bytes)
        return self.search_by_pil_image(image=image, top_k=top_k, filters=filters)

    def search_by_image_url(
        self,
        image_url: str,
        top_k: int = 5,
        filters: ImageSearchFilters | None = None,
    ) -> ImageSearchResponse:
        image = self.downloader.download_one(image_url)
        return self.search_by_pil_image(image=image, top_k=top_k, filters=filters)

    def search_similar_to_product(
        self,
        product_id: int,
        top_k: int = 5,
        filters: ImageSearchFilters | None = None,
        exclude_self: bool = True,
    ) -> ImageSearchResponse:
        """Find visually similar products using an already-indexed product's CLIP vector."""
        start = time.perf_counter()
        vector = self.store.get_vector_by_product_id(product_id)
        if vector is None:
            raise KeyError(f"Product {product_id} is not indexed in '{self.store.collection_name}'.")
        raw_hits = self.store.search(
            query_vector=vector,
            limit=top_k,
            filters=filters,
            exclude_product_id=product_id if exclude_self else None,
        )
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        results = [ImageProductResult.model_validate(hit) for hit in raw_hits]
        return ImageSearchResponse(
            results=results,
            meta=ImageSearchMeta(
                collection=self.store.collection_name,
                clip_model=self.embedder.model_name,
                total_returned=len(results),
                latency_ms=latency_ms,
            ),
        )
