"""
Resumable CLI batch indexer for CLIP (`openai/clip-vit-base-patch32`) image embeddings.
Reads products from PostgreSQL (read-only), downloads & preprocesses images with retries,
generates L2-normalized 512-dim CLIP embeddings, and upserts into `products_image`.

Does NOT modify PostgreSQL, BGE-M3, or `products_text`.

Examples:
    # Index first 20 products locally with progress and top-5 similarity check:
    python services/image-service/scripts/index_images.py --limit 20 --batch-size 8 --test-product-id 1

    # Resume indexing up to 3,000 products (recommended on GPU / >=16 GB RAM; use Colab notebook on 6 GB RAM):
    python services/image-service/scripts/index_images.py --limit 3000 --batch-size 32
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.core.config import get_settings
from app.integrations.clip_embedder import create_image_embedder
from app.integrations.image_downloader import ImageDownloader
from app.integrations.postgres_repo import PostgresImageProductRepository
from app.integrations.qdrant_image_store import QdrantImageStore
from app.schemas.image import IndexingReport
from app.services.image_service import ImageRetrievalService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Index PostgreSQL product images with CLIP into Qdrant.")
    parser.add_argument("--limit", type=int, default=3000, help="Max products to process from PostgreSQL.")
    parser.add_argument("--db-batch-size", type=int, default=64, help="Products fetched per DB batch.")
    parser.add_argument("--batch-size", type=int, default=16, help="Images per CLIP inference batch.")
    parser.add_argument("--workers", type=int, default=12, help="Concurrent image download workers.")
    parser.add_argument("--no-resume", action="store_true", help="Re-embed even if product_id is already in Qdrant.")
    parser.add_argument("--report-out", type=Path, default=SERVICE_ROOT / "exports" / "clip_indexing_report.json")
    parser.add_argument("--test-product-id", type=int, default=None, help="Verify top-5 visual search for this ID.")
    return parser.parse_args()


def main() -> None:
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    args = parse_args()
    settings = get_settings()

    repo = PostgresImageProductRepository(settings)
    embedder = create_image_embedder(settings)
    downloader = ImageDownloader(
        timeout=settings.image_download_timeout,
        max_retries=settings.image_download_retries,
        max_workers=args.workers,
    )
    store = QdrantImageStore(settings)
    service = ImageRetrievalService(embedder=embedder, store=store, downloader=downloader)

    def _progress(batch_num: int, report: IndexingReport) -> None:
        print(
            f"  Batch {batch_num}: seen={report.total_seen:,} | "
            f"ok={report.successful:,} | skipped_existing={report.skipped_existing:,} | "
            f"skipped_missing={report.skipped_missing_url:,} | failed={report.failed:,}",
            flush=True,
        )

    try:
        print(
            f"Starting CLIP image indexing ({embedder.model_name}, dim={embedder.dimension}) "
            f"-> collection '{store.collection_name}' ({settings.qdrant_mode}) [resume={not args.no_resume}]"
        )
        batches = repo.iter_product_batches(batch_size=args.db_batch_size, limit=args.limit)
        report = service.index_batches(
            product_batches=batches,
            embed_batch_size=args.batch_size,
            resume=not args.no_resume,
            on_batch_done=_progress,
        )

        args.report_out.parent.mkdir(parents=True, exist_ok=True)
        args.report_out.write_text(
            json.dumps(report.model_dump(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        print("\n=== CLIP Image Indexing Summary ===")
        print(
            json.dumps(
                {
                    "total_seen": report.total_seen,
                    "successful": report.successful,
                    "skipped_existing": report.skipped_existing,
                    "skipped_missing_url": report.skipped_missing_url,
                    "failed": report.failed,
                    "elapsed_seconds": report.elapsed_seconds,
                    "total_points_in_products_image": report.total_points_in_collection,
                    "report_file": str(args.report_out),
                },
                indent=2,
            )
        )

        if args.test_product_id is not None:
            print(f"\n=== Top-5 Visual Similarity Verification (product_id={args.test_product_id}) ===")
            res = service.search_similar_to_product(product_id=args.test_product_id, top_k=5)
            for rank, item in enumerate(res.results, start=1):
                print(
                    f"  {rank}. [{item.score:.4f}] (id={item.product_id}) {item.title} "
                    f"| subcat={item.subcategory} | brand={item.brand} | price={item.price}"
                )
    finally:
        store.close()


if __name__ == "__main__":
    main()
