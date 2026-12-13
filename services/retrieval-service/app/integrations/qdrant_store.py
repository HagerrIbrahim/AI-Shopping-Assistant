from typing import Any

from qdrant_client import QdrantClient, models

from app.core.config import Settings
from app.schemas.retrieval import SearchFilters
from app.services.text_builder import build_qdrant_payload


class QdrantProductStore:
    """Manages the Qdrant products_text collection, upserts, and filtered semantic search."""

    def __init__(self, settings: Settings, client: QdrantClient | None = None):
        self.settings = settings
        self.collection_name = settings.qdrant_collection
        self.vector_size = settings.embedding_dim
        self.client = client or self._create_client(settings)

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

    def ensure_collection(self) -> None:
        """Create the products_text collection (1024-dim, Cosine) if it does not exist."""
        if self.client.collection_exists(self.collection_name):
            return

        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=models.VectorParams(
                size=self.vector_size,
                distance=models.Distance.COSINE,
            ),
        )

        # Create payload indexes on remote Qdrant servers for fast metadata filtering
        if self.settings.qdrant_mode == "remote":
            for field_name, schema_type in (
                ("domain", models.PayloadSchemaType.KEYWORD),
                ("category", models.PayloadSchemaType.KEYWORD),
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
        """Return total number of indexed product points in the collection."""
        if not self.client.collection_exists(self.collection_name):
            return 0
        return int(self.client.count(collection_name=self.collection_name, exact=True).count)

    def upsert_products(
        self,
        products: list[dict[str, Any]],
        vectors: list[list[float]],
    ) -> int:
        """Upsert a batch of products using stable integer product_id as Qdrant point ID."""
        if len(products) != len(vectors):
            raise ValueError("Products and vectors must have the same length.")
        if not products:
            return 0

        self.ensure_collection()
        points = [
            models.PointStruct(
                id=int(product["product_id"]),
                vector=vector,
                payload=build_qdrant_payload(product),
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
    def _build_filter(filters: SearchFilters | None) -> models.Filter | None:
        if filters is None:
            return None

        conditions: list[models.Condition] = []

        if filters.domain:
            conditions.append(
                models.FieldCondition(
                    key="domain",
                    match=models.MatchValue(value=filters.domain),
                )
            )
        if filters.category:
            conditions.append(
                models.Filter(
                    should=[
                        models.FieldCondition(
                            key="category",
                            match=models.MatchValue(value=filters.category),
                        ),
                        models.FieldCondition(
                            key="subcategory",
                            match=models.MatchValue(value=filters.category),
                        ),
                        models.FieldCondition(
                            key="categories",
                            match=models.MatchValue(value=filters.category),
                        ),
                    ]
                )
            )
        if filters.brand:
            conditions.append(
                models.FieldCondition(
                    key="brand",
                    match=models.MatchValue(value=filters.brand),
                )
            )
        if filters.color:
            conditions.append(
                models.FieldCondition(
                    key="colors",
                    match=models.MatchValue(value=filters.color),
                )
            )
        if filters.size:
            conditions.append(
                models.FieldCondition(
                    key="sizes",
                    match=models.MatchValue(value=filters.size),
                )
            )
        if filters.gender:
            conditions.append(
                models.FieldCondition(
                    key="gender",
                    match=models.MatchValue(value=filters.gender),
                )
            )
        if filters.price_min is not None or filters.price_max is not None:
            conditions.append(
                models.FieldCondition(
                    key="price",
                    range=models.Range(
                        gte=filters.price_min,
                        lte=filters.price_max,
                    ),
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
        limit: int = 10,
        filters: SearchFilters | None = None,
    ) -> list[dict[str, Any]]:
        """Run semantic cosine similarity search with optional metadata filters."""
        if not self.client.collection_exists(self.collection_name):
            return []

        qdrant_filter = self._build_filter(filters)
        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            query_filter=qdrant_filter,
            limit=limit,
            with_payload=True,
        )

        results: list[dict[str, Any]] = []
        for point in response.points:
            payload = dict(point.payload or {})
            payload["product_id"] = int(payload.get("product_id", point.id))
            payload["score"] = round(float(point.score), 6)
            results.append(payload)
        return results
