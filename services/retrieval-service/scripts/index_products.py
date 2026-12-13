"""
CLI tool to inspect PostgreSQL products, generate BGE-M3 embeddings in batches,
upsert them into Qdrant, and run a quick semantic search smoke test.

Examples (run from repo root with .venv activated):
    # Step 1: Inspect PostgreSQL counts & completeness only
    python services/retrieval-service/scripts/index_products.py --inspect-only

    # Step 2: Index first 500 products with BGE-M3 into local Qdrant
    python services/retrieval-service/scripts/index_products.py --limit 500 --batch-size 16

    # Step 3: Run a quick multilingual query after indexing
    python services/retrieval-service/scripts/index_products.py --limit 500 --test-query "فستان صيفي مشجر"
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.core.config import get_settings
from app.integrations.embedder import create_embedder
from app.integrations.postgres_repo import PostgresProductRepository
from app.integrations.qdrant_store import QdrantProductStore
from app.schemas.retrieval import RetrievalRequest
from app.services.retrieval_service import RetrievalService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Index PostgreSQL products into Qdrant using BGE-M3.")
    parser.add_argument(
        "--inspect-only",
        action="store_true",
        help="Only print PostgreSQL product counts and field completeness without embedding.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of products to index (recommended: 500 for first CPU test).",
    )
    parser.add_argument(
        "--db-batch-size",
        type=int,
        default=100,
        help="Number of products fetched per PostgreSQL batch.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=None,
        help="Embedding batch size passed to BGE-M3 (defaults to EMBEDDING_BATCH_SIZE).",
    )
    parser.add_argument(
        "--test-query",
        type=str,
        default=None,
        help="Optional query to run against Qdrant after indexing.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Number of results to display for --test-query.",
    )
    return parser.parse_args()


def main() -> None:
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    args = parse_args()
    settings = get_settings()
    repo = PostgresProductRepository(settings)

    print("=== Step 1: Inspecting PostgreSQL Catalog ===")
    stats = repo.inspect_catalog()
    print(json.dumps(stats, indent=2, ensure_ascii=False))

    if args.inspect_only:
        return

    embed_batch_size = args.batch_size or settings.embedding_batch_size

    print(f"\n=== Step 2: Initializing Embedder ({settings.embedding_provider}: {settings.embedding_model}) ===")
    embedder = create_embedder(settings)

    print(f"=== Step 3: Initializing Qdrant ({settings.qdrant_mode}, collection={settings.qdrant_collection}) ===")
    store = QdrantProductStore(settings)
    store.ensure_collection()
    service = RetrievalService(embedder=embedder, store=store)

    total_indexed = 0
    started = time.perf_counter()

    print(f"\n=== Step 4: Batch Indexing Products (limit={args.limit or 'ALL'}, embed_batch_size={embed_batch_size}) ===")
    for batch_num, batch in enumerate(
        repo.iter_product_batches(batch_size=args.db_batch_size, limit=args.limit),
        start=1,
    ):
        batch_start = time.perf_counter()
        count = service.index_batch(
            products=batch,
            batch_size=embed_batch_size,
            max_length=settings.embedding_max_length,
        )
        total_indexed += count
        elapsed = time.perf_counter() - batch_start
        print(f"  Batch {batch_num}: upserted {count} products in {elapsed:.2f}s (total={total_indexed})")

    total_elapsed = time.perf_counter() - started
    print(
        f"\nIndexing complete: {total_indexed} products upserted in {total_elapsed:.2f}s. "
        f"Total points in '{store.collection_name}': {store.count_points()}"
    )

    if args.test_query:
        print(f"\n=== Step 5: Test Semantic Search ('{args.test_query}') ===")
        response = service.retrieve(
            RetrievalRequest(query=args.test_query, top_k=args.top_k)
        )
        for rank, item in enumerate(response.results, start=1):
            print(
                f"  {rank}. [{item.score:.4f}] (id={item.product_id}) {item.title} "
                f"| cat={item.category} | brand={item.brand} | price={item.price} {item.currency}"
            )


if __name__ == "__main__":
    main()
