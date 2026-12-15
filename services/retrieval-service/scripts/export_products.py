"""
Export products from PostgreSQL (savi_db) into a JSONL file ready for GPU batch
embedding in Google Colab (BAAI/bge-m3).

Each line contains:
    {"product_id": 123, "text": "...", "payload": {...}}

Examples (run from repo root with .venv activated):
    # Export all products currently in PostgreSQL
    python services/retrieval-service/scripts/export_products.py

    # Export first 1000 products to a custom path
    python services/retrieval-service/scripts/export_products.py --limit 1000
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
from app.integrations.postgres_repo import PostgresProductRepository
from app.services.text_builder import build_qdrant_payload, prepare_product_text

DEFAULT_OUTPUT = SERVICE_ROOT / "exports" / "products_export.jsonl"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export PostgreSQL products to JSONL for Colab GPU embedding.")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Destination JSONL file (default: {DEFAULT_OUTPUT}).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional maximum number of products to export.",
    )
    parser.add_argument(
        "--min-id",
        type=int,
        default=0,
        help="Only export products with product_id greater than this value (for incremental indexing).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=500,
        help="PostgreSQL fetch batch size.",
    )
    return parser.parse_args()


def export_products(
    output_path: Path,
    limit: int | None = None,
    batch_size: int = 500,
    min_product_id: int = 0,
) -> int:
    settings = get_settings()
    repo = PostgresProductRepository(settings)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    exported = 0

    with output_path.open("w", encoding="utf-8") as fh:
        for batch in repo.iter_product_batches(
            batch_size=batch_size,
            limit=limit,
            min_product_id=min_product_id,
        ):
            for product in batch:
                record = {
                    "product_id": int(product["product_id"]),
                    "text": prepare_product_text(product),
                    "payload": build_qdrant_payload(product),
                }
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                exported += 1

    return exported


def main() -> None:
    args = parse_args()
    count = export_products(
        output_path=args.output,
        limit=args.limit,
        batch_size=args.batch_size,
        min_product_id=args.min_id,
    )
    size_mb = args.output.stat().st_size / (1024 * 1024) if args.output.exists() else 0.0
    print(f"Exported {count:,} products to {args.output} ({size_mb:.2f} MB).")


if __name__ == "__main__":
    main()
