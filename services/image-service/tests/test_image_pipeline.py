import io
import json
import math
from typing import Any

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image
from qdrant_client import QdrantClient, models

from app.core.config import Settings
from app.integrations.clip_embedder import MockCLIPImageEmbedder
from app.integrations.image_downloader import ImageDownloader, ImageDownloadError
from app.integrations.postgres_repo import build_image_qdrant_payload
from app.integrations.qdrant_image_store import QdrantImageStore
from app.main import create_app
from app.services.image_service import ImageRetrievalService


def _solid_image(rgb: tuple[int, int, int]) -> Image.Image:
    return Image.new("RGB", (64, 64), color=rgb)


def _solid_image_bytes(rgb: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    _solid_image(rgb).save(buf, format="JPEG")
    return buf.getvalue()


class FakeImageDownloader(ImageDownloader):
    """Deterministic downloader returning colored images or raising on broken URLs."""

    def __init__(self, url_map: dict[str, Image.Image | Exception]):
        super().__init__(timeout=1.0, max_retries=1, max_workers=2)
        self._url_map = url_map

    def download_one(self, url: str, client: Any = None) -> Image.Image:
        if url not in self._url_map:
            raise ImageDownloadError(f"404 Not Found: {url}")
        entry = self._url_map[url]
        if isinstance(entry, Exception):
            raise entry
        return entry


SAMPLE_PRODUCTS = [
    {
        "product_id": 1,
        "title": "Red Running Shoes",
        "domain": "Fashion",
        "category": "Footwear",
        "subcategory": "Sports Shoes",
        "categories": ["Footwear", "Sports Shoes"],
        "brand": "Nike",
        "description": "Bright red athletic running shoes.",
        "price": 1500.0,
        "currency": "INR",
        "rating": 4.7,
        "rating_count": 20,
        "image_url": "http://img/red_1.jpg",
        "colors": ["Red"],
        "sizes": ["42"],
        "gender": "Men",
        "style": "Sports",
        "material": "Mesh",
    },
    {
        "product_id": 2,
        "title": "Crimson Track Sneakers",
        "domain": "Fashion",
        "category": "Footwear",
        "subcategory": "Sports Shoes",
        "categories": ["Footwear", "Sports Shoes"],
        "brand": "Puma",
        "description": "Crimson red sporty sneakers.",
        "price": 1400.0,
        "currency": "INR",
        "rating": 4.5,
        "rating_count": 12,
        "image_url": "http://img/red_2.jpg",
        "colors": ["Red"],
        "sizes": ["42"],
        "gender": "Men",
        "style": "Sports",
        "material": "Mesh",
    },
    {
        "product_id": 3,
        "title": "Blue Formal Shirt",
        "domain": "Fashion",
        "category": "Apparel",
        "subcategory": "Shirts",
        "categories": ["Apparel", "Shirts"],
        "brand": "Genesis",
        "description": "Navy blue formal cotton shirt.",
        "price": 1100.0,
        "currency": "INR",
        "rating": None,
        "rating_count": 0,
        "image_url": "http://img/blue_1.jpg",
        "colors": ["Blue"],
        "sizes": ["L"],
        "gender": "Men",
        "style": "Formal",
        "material": "Cotton",
    },
    {
        "product_id": 4,
        "title": "Green Casual T-Shirt",
        "domain": "Fashion",
        "category": "Apparel",
        "subcategory": "Tshirts",
        "categories": ["Apparel", "Tshirts"],
        "brand": "Wrangler",
        "description": "Soft green cotton tee.",
        "price": 700.0,
        "currency": "INR",
        "rating": None,
        "rating_count": 0,
        "image_url": "http://img/green_1.jpg",
        "colors": ["Green"],
        "sizes": ["M"],
        "gender": "Men",
        "style": "Casual",
        "material": "Cotton",
    },
    {
        "product_id": 5,
        "title": "Yellow Summer Dress",
        "domain": "Fashion",
        "category": "Apparel",
        "subcategory": "Dresses",
        "categories": ["Apparel", "Dresses"],
        "brand": "Zara",
        "description": "Bright yellow sundress.",
        "price": 1200.0,
        "currency": "INR",
        "rating": None,
        "rating_count": 0,
        "image_url": "http://img/yellow_1.jpg",
        "colors": ["Yellow"],
        "sizes": ["S"],
        "gender": "Women",
        "style": "Casual",
        "material": "Cotton",
    },
    {
        "product_id": 6,
        "title": "Black Leather Handbag",
        "domain": "Fashion",
        "category": "Accessories",
        "subcategory": "Handbags",
        "categories": ["Accessories", "Handbags"],
        "brand": "Murcia",
        "description": "Black structured tote bag.",
        "price": 1350.0,
        "currency": "INR",
        "rating": None,
        "rating_count": 0,
        "image_url": "http://img/dark_1.jpg",
        "colors": ["Black"],
        "sizes": [],
        "gender": "Women",
        "style": "Formal",
        "material": "Leather",
    },
    {
        "product_id": 7,
        "title": "Missing URL Item",
        "domain": "Fashion",
        "category": "Apparel",
        "subcategory": "Tops",
        "categories": ["Apparel", "Tops"],
        "brand": "NoImg",
        "description": "Has no image URL.",
        "price": 500.0,
        "currency": "INR",
        "rating": None,
        "rating_count": 0,
        "image_url": None,
        "colors": [],
        "sizes": [],
        "gender": "Women",
        "style": "Casual",
        "material": None,
    },
    {
        "product_id": 8,
        "title": "Broken URL Item",
        "domain": "Fashion",
        "category": "Apparel",
        "subcategory": "Tops",
        "categories": ["Apparel", "Tops"],
        "brand": "BrokenImg",
        "description": "Image returns 404.",
        "price": 600.0,
        "currency": "INR",
        "rating": None,
        "rating_count": 0,
        "image_url": "http://img/broken_404.jpg",
        "colors": [],
        "sizes": [],
        "gender": "Women",
        "style": "Casual",
        "material": None,
    },
]


def _make_fake_downloader() -> FakeImageDownloader:
    return FakeImageDownloader(
        {
            "http://img/red_1.jpg": _solid_image((220, 30, 30)),
            "http://img/red_2.jpg": _solid_image((210, 35, 35)),
            "http://img/blue_1.jpg": _solid_image((20, 40, 220)),
            "http://img/green_1.jpg": _solid_image((20, 200, 40)),
            "http://img/yellow_1.jpg": _solid_image((230, 220, 30)),
            "http://img/dark_1.jpg": _solid_image((25, 25, 25)),
            "http://img/broken_404.jpg": ImageDownloadError("HTTP 404"),
        }
    )


def test_clip_vectors_are_512_dim_and_l2_normalized() -> None:
    embedder = MockCLIPImageEmbedder(dimension=512)
    vecs = embedder.embed_images([_solid_image((220, 30, 30)), _solid_image((20, 40, 220))])
    assert len(vecs) == 2
    for vec in vecs:
        assert len(vec) == 512
        norm = math.sqrt(sum(v * v for v in vec))
        assert abs(norm - 1.0) < 1e-5


def test_separate_collection_preserves_products_text_and_supports_resume() -> None:
    shared_client = QdrantClient(":memory:")

    # Seed an existing products_text collection (1024-dim) to verify it stays untouched
    shared_client.create_collection(
        collection_name="products_text",
        vectors_config=models.VectorParams(size=1024, distance=models.Distance.COSINE),
    )
    shared_client.upsert(
        collection_name="products_text",
        points=[
            models.PointStruct(id=1, vector=[0.1] * 1024, payload={"product_id": 1, "title": "Text Point"}),
        ],
    )

    settings = Settings(
        clip_provider="mock",
        clip_dim=512,
        qdrant_mode="memory",
        qdrant_image_collection="products_image",
    )
    store = QdrantImageStore(settings, client=shared_client)
    service = ImageRetrievalService(
        embedder=MockCLIPImageEmbedder(dimension=512),
        store=store,
        downloader=_make_fake_downloader(),
    )

    # First run: 6 valid, 1 missing URL (skipped), 1 broken URL (failed)
    report1 = service.index_batches([SAMPLE_PRODUCTS], embed_batch_size=4, resume=True)
    assert report1.total_seen == 8
    assert report1.successful == 6
    assert report1.skipped_existing == 0
    assert report1.skipped_missing_url == 1
    assert report1.failed == 1
    assert report1.total_points_in_collection == 6

    # Resume run: all 6 already indexed should be skipped (0 re-embedded!)
    report2 = service.index_batches([SAMPLE_PRODUCTS], embed_batch_size=4, resume=True)
    assert report2.successful == 0
    assert report2.skipped_existing == 6
    assert report2.skipped_missing_url == 1
    assert report2.failed == 1
    assert report2.total_points_in_collection == 6

    # Confirm products_text is 100% untouched
    assert shared_client.count("products_text", exact=True).count == 1
    assert shared_client.get_collection("products_text").config.params.vectors.size == 1024
    assert shared_client.get_collection("products_image").config.params.vectors.size == 512


def test_top_5_image_similarity_search_and_routes() -> None:
    settings = Settings(
        clip_provider="mock",
        clip_dim=512,
        qdrant_mode="memory",
        qdrant_image_collection="products_image",
    )
    embedder = MockCLIPImageEmbedder(dimension=512)
    store = QdrantImageStore(settings)
    downloader = _make_fake_downloader()
    app = create_app(settings=settings, embedder=embedder, store=store, downloader=downloader)
    app.state.image_service.index_batches([SAMPLE_PRODUCTS], resume=True)

    client = TestClient(app)

    # Health check
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["indexed_image_points"] == 6
    assert health.json()["qdrant_image_collection"] == "products_image"

    # Similar to product #1 (Red Running Shoes) -> Top-5 returned, #2 (Crimson Sneakers) ranked #1!
    sim_resp = client.get("/api/v1/image/similar/1?top_k=5")
    assert sim_resp.status_code == 200
    hits = sim_resp.json()["results"]
    assert len(hits) == 5
    assert hits[0]["product_id"] == 2
    assert all(h["product_id"] != 1 for h in hits)

    # Search by uploaded image bytes (red query image -> finds red shoes #1 & #2 at top!)
    upload_resp = client.post(
        "/api/v1/image/search/upload?top_k=5",
        files={"file": ("query.jpg", _solid_image_bytes((218, 32, 32)), "image/jpeg")},
    )
    assert upload_resp.status_code == 200
    upload_hits = upload_resp.json()["results"]
    assert len(upload_hits) == 5
    assert {upload_hits[0]["product_id"], upload_hits[1]["product_id"]} == {1, 2}

    # Search by URL
    url_resp = client.post(
        "/api/v1/image/search/url",
        json={"image_url": "http://img/blue_1.jpg", "top_k": 5},
    )
    assert url_resp.status_code == 200
    assert url_resp.json()["results"][0]["product_id"] == 3


def test_import_image_embeddings_npz_with_resume(tmp_path) -> None:
    from scripts.import_image_embeddings import import_image_vectors

    valid_products = SAMPLE_PRODUCTS[:6]
    products_file = tmp_path / "products_image_export_3000.jsonl"
    with products_file.open("w", encoding="utf-8") as fh:
        for p in valid_products:
            payload = build_image_qdrant_payload(p)
            fh.write(
                json.dumps(
                    {
                        "product_id": payload["product_id"],
                        "image_url": payload["image_url"],
                        "payload": payload,
                    }
                )
                + "\n"
            )

    embedder = MockCLIPImageEmbedder(dimension=512)
    downloader = _make_fake_downloader()
    imgs = [downloader.download_one(p["image_url"]) for p in valid_products]
    vecs = np.array(embedder.embed_images(imgs), dtype=np.float32)
    ids = np.array([p["product_id"] for p in valid_products], dtype=np.int64)
    vectors_file = tmp_path / "clip_image_vectors.npz"
    np.savez_compressed(vectors_file, product_ids=ids, embeddings=vecs)

    settings = Settings(
        clip_provider="mock",
        clip_dim=512,
        qdrant_mode="memory",
        qdrant_image_collection="products_image",
    )
    store = QdrantImageStore(settings)

    stats1 = import_image_vectors(products_file, vectors_file, store, resume=True)
    assert stats1["successful"] == 6
    assert stats1["skipped_existing"] == 0
    assert store.count_points() == 6

    stats2 = import_image_vectors(products_file, vectors_file, store, resume=True)
    assert stats2["successful"] == 0
    assert stats2["skipped_existing"] == 6
    assert store.count_points() == 6
