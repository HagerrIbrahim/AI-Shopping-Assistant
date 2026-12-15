"""
Export products from PostgreSQL (savi_db, read-only) into a JSONL file containing
each product's ID, primary image_url, and full Qdrant payload — ready for fast
CLIP GPU embedding on Google Colab (`openai/clip-vit-base-patch32`).

Usage:
    python services/image-service/scripts/export_products_for_clip.py --limit 3000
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
from app.integrations.postgres_repo import (
    PostgresImageProductRepository,
    build_image_qdrant_payload,
)

DEFAULT_OUTPUT = SERVICE_ROOT / "exports" / "products_image_export_3000.jsonl"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export PostgreSQL products for CLIP image embedding.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--limit", type=int, default=3000)
    parser.add_argument("--min-id", type=int, default=0)
    parser.add_argument("--batch-size", type=int, default=500)
    return parser.parse_args()


def export_for_clip(
    output_path: Path,
    limit: int | None = 3000,
    min_product_id: int = 0,
    batch_size: int = 500,
) -> tuple[int, int]:
    settings = get_settings()
    repo = PostgresImageProductRepository(settings)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    exported = 0
    missing_url = 0

    with output_path.open("w", encoding="utf-8") as fh:
        for batch in repo.iter_product_batches(
            batch_size=batch_size,
            limit=limit,
            min_product_id=min_product_id,
        ):
            for product in batch:
                payload = build_image_qdrant_payload(product)
                if not payload.get("image_url"):
                    missing_url += 1
                record = {
                    "product_id": payload["product_id"],
                    "image_url": payload["image_url"],
                    "payload": payload,
                }
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                exported += 1

    return exported, missing_url


def main() -> None:
    args = parse_args()
    exported, missing = export_for_clip(
        output_path=args.output,
        limit=args.limit,
        min_product_id=args.min_id,
        batch_size=args.batch_size,
    )
    size_mb = args.output.stat().st_size / (1024 * 1024) if args.output.exists() else 0.0
    print(
        f"Exported {exported:,} products ({missing:,} missing image_url) "
        f"to {args.output} ({size_mb:.2f} MB)."
    )


if __name__ == "__main__":
    main()
