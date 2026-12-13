from fastapi.testclient import TestClient

from app.core.config import Settings
from app.integrations.embedder import MockEmbedder
from app.integrations.qdrant_store import QdrantProductStore
from app.main import create_app
from app.services.text_builder import build_qdrant_payload, prepare_product_text


SAMPLE_PRODUCTS = [
    {
        "product_id": 101,
        "title": "Floral Summer Cotton Dress",
        "domain": "Fashion",
        "category": "Dresses",
        "subcategory": "Summer Dresses",
        "categories": ["Dresses", "Summer Dresses"],
        "brand": "Zara",
        "description": "Lightweight breathable cotton floral dress for warm weather.",
        "price": 1200.0,
        "currency": "EGP",
        "rating": 4.8,
        "rating_count": 42,
        "image_url": "https://example.com/dress.jpg",
        "colors": ["Pink", "White"],
        "sizes": ["S", "M", "L"],
        "gender": "Women",
        "style": "Casual",
        "material": "Cotton",
        "features": ["Breathable fabric", "Floral print"],
    },
    {
        "product_id": 102,
        "title": "Nike Running Sports Shoes Black",
        "domain": "Fashion",
        "category": "Sports Shoes",
        "subcategory": "Running Shoes",
        "categories": ["Sports Shoes", "Running Shoes"],
        "brand": "Nike",
        "description": "Cushioned lightweight running shoes for daily training.",
        "price": 2400.0,
        "currency": "EGP",
        "rating": 4.9,
        "rating_count": 120,
        "image_url": "https://example.com/nike.jpg",
        "colors": ["Black"],
        "sizes": ["41", "42", "43"],
        "gender": "Men",
        "style": "Sporty",
        "material": "Mesh",
        "features": ["Air cushion sole"],
    },
    {
        "product_id": 103,
        "title": "Black Leather Handbag Tote",
        "domain": "Fashion",
        "category": "Handbags",
        "subcategory": "Tote Bags",
        "categories": ["Handbags", "Tote Bags"],
        "brand": "Parfois",
        "description": "Structured black leather handbag for university and work.",
        "price": 950.0,
        "currency": "EGP",
        "rating": 4.6,
        "rating_count": 19,
        "image_url": "https://example.com/bag.jpg",
        "colors": ["Black"],
        "sizes": [],
        "gender": "Women",
        "style": "Formal",
        "material": "Leather",
        "features": ["Inner laptop pocket"],
    },
]


def _make_seeded_client() -> TestClient:
    settings = Settings(
        embedding_provider="mock",
        embedding_model="mock-bge-m3",
        embedding_dim=1024,
        qdrant_mode="memory",
        qdrant_collection="products_text_test",
    )
    embedder = MockEmbedder(dimension=1024)
    store = QdrantProductStore(settings)
    app = create_app(settings=settings, embedder=embedder, store=store)
    app.state.retrieval_service.index_batch(SAMPLE_PRODUCTS)
    return TestClient(app)


def test_prepare_product_text_skips_missing_and_numeric_fields() -> None:
    text = prepare_product_text(
        {
            "product_id": 1,
            "title": "Floral Summer Dress",
            "category": "Apparel",
            "subcategory": "Dresses",
            "brand": "  ",
            "description": "Soft cotton dress. Wash Care Machine Wash separately in cold water Do not Bleach.",
            "features": ["Usage: Casual", "Year: 2011", "Secondary Color: NA", "Sizes: S, M"],
            "price": 1500.0,
            "rating": 4.9,
        }
    )
    assert "Product: Floral Summer Dress" in text
    assert "Type: Dresses" in text
    assert "Description: Soft cotton dress" in text
    assert "Wash Care" not in text
    assert "Year: 2011" not in text
    assert "Secondary Color: NA" not in text
    assert "Brand:" not in text
    assert "1500" not in text
    assert "4.9" not in text


def test_build_qdrant_payload_keeps_numeric_and_filter_fields() -> None:
    payload = build_qdrant_payload(SAMPLE_PRODUCTS[0])
    assert payload["product_id"] == 101
    assert payload["price"] == 1200.0
    assert payload["rating"] == 4.8
    assert payload["colors"] == ["Pink", "White"]
    assert payload["gender"] == "Women"


def test_upsert_is_idempotent_with_stable_product_ids() -> None:
    client = _make_seeded_client()
    # Re-index the exact same products: count should remain 3, not 6
    client.app.state.retrieval_service.index_batch(SAMPLE_PRODUCTS)
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["indexed_points"] == 3


def test_semantic_search_returns_most_relevant_product() -> None:
    client = _make_seeded_client()
    response = client.post(
        "/api/v1/retrieve",
        json={"query": "floral cotton summer dress", "top_k": 3},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["total_returned"] == 3
    assert body["results"][0]["product_id"] == 101


def test_semantic_search_with_price_and_color_filters() -> None:
    client = _make_seeded_client()
    response = client.post(
        "/api/v1/retrieve",
        json={
            "query": "black fashion item",
            "top_k": 5,
            "filters": {"color": "Black", "price_max": 1500},
        },
    )
    assert response.status_code == 200
    results = response.json()["results"]
    assert len(results) == 1
    assert results[0]["product_id"] == 103
    assert results[0]["price"] <= 1500


def test_blank_query_returns_422() -> None:
    client = _make_seeded_client()
    response = client.post("/api/v1/retrieve", json={"query": "   "})
    assert response.status_code == 422


def test_hf_api_embedder_parses_single_and_batch_vectors() -> None:
    from app.integrations.embedder import HuggingFaceAPIEmbedder

    embedder = HuggingFaceAPIEmbedder(api_key="hf_dummy", dimension=4)
    single = embedder._parse_vectors([3.0, 4.0, 0.0, 0.0], expected_count=1)
    assert len(single) == 1
    assert abs(single[0][0] - 0.6) < 1e-6
    assert abs(single[0][1] - 0.8) < 1e-6

    batch = embedder._parse_vectors([[1.0, 0.0, 0.0, 0.0], [0.0, 2.0, 0.0, 0.0]], expected_count=2)
    assert len(batch) == 2
    assert abs(batch[1][1] - 1.0) < 1e-6


def test_import_embeddings_from_colab_npz(tmp_path) -> None:
    import json
    import numpy as np
    from scripts.import_embeddings import import_embeddings_into_store

    products_file = tmp_path / "products_export.jsonl"
    with products_file.open("w", encoding="utf-8") as fh:
        for prod in SAMPLE_PRODUCTS:
            fh.write(
                json.dumps(
                    {
                        "product_id": prod["product_id"],
                        "text": prepare_product_text(prod),
                        "payload": build_qdrant_payload(prod),
                    }
                )
                + "\n"
            )

    embedder = MockEmbedder(dimension=1024)
    vecs = np.array(
        embedder.embed_texts([prepare_product_text(p) for p in SAMPLE_PRODUCTS]),
        dtype=np.float32,
    )
    ids = np.array([p["product_id"] for p in SAMPLE_PRODUCTS], dtype=np.int64)
    vectors_file = tmp_path / "bge_m3_vectors.npz"
    np.savez_compressed(vectors_file, product_ids=ids, embeddings=vecs)

    settings = Settings(
        embedding_provider="mock",
        embedding_dim=1024,
        qdrant_mode="memory",
        qdrant_collection="products_import_test",
    )
    store = QdrantProductStore(settings)
    count = import_embeddings_into_store(products_file, vectors_file, store)
    assert count == 3
    assert store.count_points() == 3


def test_smart_filter_fallback_tiers() -> None:
    client = _make_seeded_client()

    # Case 4: Unfiltered semantic search (no category or attributes)
    unfiltered = client.post(
        "/api/v1/retrieve",
        json={"query": "floral cotton dress", "top_k": 3},
    )
    assert unfiltered.status_code == 200
    assert unfiltered.json()["meta"]["filter_mode"] == "unfiltered"
    assert unfiltered.json()["results"][0]["product_id"] == 101

    # Tier 1: Strict filter matches
    strict = client.post(
        "/api/v1/retrieve",
        json={
            "query": "running shoes",
            "top_k": 3,
            "filters": {"category": "Sports Shoes", "color": "Black", "gender": "Men"},
        },
    )
    assert strict.status_code == 200
    assert strict.json()["meta"]["filter_mode"] == "strict"
    assert strict.json()["results"][0]["product_id"] == 102

    # Tier 2: Relaxed category fallback (color "Purple" doesn't exist in Dresses, keeps Dresses!)
    relaxed = client.post(
        "/api/v1/retrieve",
        json={
            "query": "summer dress",
            "top_k": 3,
            "filters": {"category": "Dresses", "color": "Purple"},
        },
    )
    assert relaxed.status_code == 200
    assert relaxed.json()["meta"]["filter_mode"] == "relaxed_category"
    assert relaxed.json()["results"][0]["product_id"] == 101

    # Tier 3: Semantic fallback (category "Watches" has 0 products -> falls back to pure semantic)
    fallback = client.post(
        "/api/v1/retrieve",
        json={
            "query": "black leather handbag",
            "top_k": 3,
            "filters": {"category": "Watches", "price_max": 1500},
        },
    )
    assert fallback.status_code == 200
    assert fallback.json()["meta"]["filter_mode"] == "semantic_fallback"
    assert fallback.json()["results"][0]["product_id"] == 103
