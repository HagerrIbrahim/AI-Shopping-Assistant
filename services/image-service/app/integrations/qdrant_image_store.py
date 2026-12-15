from __future__ import annotations

from typing import Any

from qdrant_client import QdrantClient, models

from app.core.config import Settings
from app.integrations.postgres_repo import build_image_qdrant_payload
from app.schemas.image import ImageSearchFilters


class QdrantImageStore:
    """
    Manages the separate `products_image` collection (512-dim, Cosine) inside the
    existing Qdrant instance without modifying `products_text`.
    """

    def __init__(self, settings: Settings, client: QdrantClient | None = None):
        self.settings = settings
        self.collection_name = settings.qdrant_image_collection
        self.vector_size = settings.clip_dim
        self._client = client

    @property
    def client(self) -> QdrantClient:
        if self._client is None:
            self._client = self._create_client(self.settings)
        return self._client

    @staticmethod
    def _create_client(settings: Settings) -> QdrantClient:
        if settings.qdrant_mode == "memory":
            return QdrantClient(":memory:")
        if settings.qdrant_mode == "local":
            return QdrantClient(path=settings.qdrant_path)
        if settings.qdrant_mode == "remote":
            return QdrantClient(
                url=settings.qdrant_url,
                api_key=settings.qdrant_api_key or None,
            )
        raise ValueError(f"Unsupported QDRANT_MODE: {settings.qdrant_mode}")

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def ensure_collection(self) -> None:
        """Create `products_image` (512-dim, Cosine) if missing. Never touches `products_text`."""
        if self.client.collection_exists(self.collection_name):
            return

        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=models.VectorParams(
                size=self.vector_size,
                distance=models.Distance.COSINE,
            ),
        )

        if self.settings.qdrant_mode == "remote":
            for field_name, schema_type in (
                ("domain", models.PayloadSchemaType.KEYWORD),
                ("category", models.PayloadSchemaType.KEYWORD),
                ("subcategory", models.PayloadSchemaType.KEYWORD),
                ("categories", models.PayloadSchemaType.KEYWORD),
                ("brand", models.PayloadSchemaType.KEYWORD),
                ("colors", models.PayloadSchemaType.KEYWORD),
                ("sizes", models.PayloadSchemaType.KEYWORD),
                ("gender", models.PayloadSchemaType.KEYWORD),
                ("price", models.PayloadSchemaType.FLOAT),
                ("rating", models.PayloadSchemaType.FLOAT),
            ):
                self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name=field_name,
                    field_schema=schema_type,
                )

    def count_points(self) -> int:
        if not self.client.collection_exists(self.collection_name):
            return 0
        return int(self.client.count(collection_name=self.collection_name, exact=True).count)

    def get_existing_ids(self, product_ids: list[int]) -> set[int]:
        """Return the subset of product_ids already present in `products_image` (for resume support)."""
        if not product_ids or not self.client.collection_exists(self.collection_name):
            return set()
        records = self.client.retrieve(
            collection_name=self.collection_name,
            ids=[int(pid) for pid in product_ids],
            with_payload=False,
            with_vectors=False,
        )
        return {int(rec.id) for rec in records}

    def get_vector_by_product_id(self, product_id: int) -> list[float] | None:
        """Fetch an indexed product's 512-dim CLIP vector from `products_image`."""
        if not self.client.collection_exists(self.collection_name):
            return None
        records = self.client.retrieve(
            collection_name=self.collection_name,
            ids=[int(product_id)],
            with_payload=False,
            with_vectors=True,
        )
        if not records or records[0].vector is None:
            return None
        return [float(x) for x in records[0].vector]

    def upsert_products(
        self,
        products: list[dict[str, Any]],
        vectors: list[list[float]],
        already_formatted_payloads: bool = False,
    ) -> int:
        """Idempotently upsert CLIP vectors using stable integer product_id."""
        if len(products) != len(vectors):
            raise ValueError("Products and vectors must have the same length.")
        if not products:
            return 0

        self.ensure_collection()
        points = [
            models.PointStruct(
                id=int(product["product_id"]),
                vector=vector,
                payload=(
                    product
                    if already_formatted_payloads
                    else build_image_qdrant_payload(product)
                ),
            )
            for product, vector in zip(products, vectors)
        ]
        self.client.upsert(
            collection_name=self.collection_name,
            points=points,
            wait=True,
        )
        return len(points)

    @staticmethod
    def _build_filter(filters: ImageSearchFilters | None) -> models.Filter | None:
        if filters is None:
            return None

        conditions: list[models.Condition] = []
        if filters.domain:
            conditions.append(
                models.FieldCondition(key="domain", match=models.MatchValue(value=filters.domain))
            )
        if filters.category:
            conditions.append(
                models.Filter(
                    should=[
                        models.FieldCondition(key="category", match=models.MatchValue(value=filters.category)),
                        models.FieldCondition(key="subcategory", match=models.MatchValue(value=filters.category)),
                        models.FieldCondition(key="categories", match=models.MatchValue(value=filters.category)),
                    ]
                )
            )
        if filters.brand:
            conditions.append(
                models.FieldCondition(key="brand", match=models.MatchValue(value=filters.brand))
            )
        if filters.color:
            conditions.append(
                models.FieldCondition(key="colors", match=models.MatchValue(value=filters.color))
            )
        if filters.size:
            conditions.append(
                models.FieldCondition(key="sizes", match=models.MatchValue(value=filters.size))
            )
        if filters.gender:
            conditions.append(
                models.FieldCondition(key="gender", match=models.MatchValue(value=filters.gender))
            )
        if filters.price_min is not None or filters.price_max is not None:
            conditions.append(
                models.FieldCondition(
                    key="price",
                    range=models.Range(gte=filters.price_min, lte=filters.price_max),
                )
            )
        if filters.min_rating is not None:
            conditions.append(
                models.FieldCondition(
                    key="rating",
                    range=models.Range(gte=filters.min_rating),
                )
            )
        return models.Filter(must=conditions) if conditions else None

    def search(
        self,
        query_vector: list[float],
        limit: int = 5,
        filters: ImageSearchFilters | None = None,
        exclude_product_id: int | None = None,
    ) -> list[dict[str, Any]]:
        """Search `products_image` by Cosine similarity."""
        if not self.client.collection_exists(self.collection_name):
            return []

        qdrant_filter = self._build_filter(filters)
        fetch_limit = limit + (1 if exclude_product_id is not None else 0)
        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            query_filter=qdrant_filter,
            limit=fetch_limit,
            with_payload=True,
        )

        results: list[dict[str, Any]] = []
        for point in response.points:
            pid = int((point.payload or {}).get("product_id", point.id))
            if exclude_product_id is not None and pid == exclude_product_id:
                continue
            payload = dict(point.payload or {})
            payload["product_id"] = pid
            payload["score"] = round(float(point.score), 6)
            results.append(payload)
            if len(results) >= limit:
                break
        return results
