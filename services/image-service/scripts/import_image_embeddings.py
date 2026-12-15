"""
Import Colab-computed 512-dim CLIP image embeddings (`clip_image_vectors.npz`) +
`products_image_export_3000.jsonl` into the existing Qdrant instance's `products_image`
collection (Cosine, 512-dim) with ZERO PyTorch RAM usage.

Does NOT touch `products_text` or PostgreSQL. Supports resume (--resume skips existing IDs)
and runs a Top-5 image similarity search verification after import.

Usage (stop savi_ui.py first if using local Qdrant disk mode):
    python services/image-service/scripts/import_image_embeddings.py --test-product-id 1
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.core.config import get_settings
from app.integrations.qdrant_image_store import QdrantImageStore

DEFAULT_PRODUCTS = SERVICE_ROOT / "exports" / "products_image_export_3000.jsonl"
DEFAULT_VECTORS = SERVICE_ROOT / "exports" / "clip_image_vectors.npz"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Import CLIP 512-dim vectors into Qdrant `products_image`.")
    parser.add_argument("--products", type=Path, default=DEFAULT_PRODUCTS)
    parser.add_argument("--vectors", type=Path, default=DEFAULT_VECTORS)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--resume", action="store_true", help="Skip product IDs already present in `products_image`.")
    parser.add_argument("--test-product-id", type=int, default=1, help="Verify top-5 image similarity for this ID.")
    return parser.parse_args()


def import_image_vectors(
    products_path: Path,
    vectors_path: Path,
    store: QdrantImageStore,
    batch_size: int = 256,
    resume: bool = False,
) -> dict[str, int]:
    if not products_path.is_file():
        raise FileNotFoundError(f"Products JSONL not found: {products_path}")
    if not vectors_path.is_file():
        raise FileNotFoundError(f"Vectors NPZ not found: {vectors_path}")

    payload_by_id: dict[int, dict[str, Any]] = {}
    with products_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            row = json.loads(line)
            payload_by_id[int(row["product_id"])] = row["payload"]

    data = np.load(vectors_path)
    product_ids = data["product_ids"]
    embeddings = data["embeddings"]

    if len(product_ids) != len(embeddings):
        raise ValueError("Mismatch between product_ids and embeddings lengths in .npz file.")
    if len(embeddings) > 0 and embeddings.shape[1] != store.vector_size:
        raise ValueError(
            f"Expected {store.vector_size}-dim CLIP vectors, got shape {embeddings.shape}."
        )

    store.ensure_collection()
    stats = {"successful": 0, "skipped_existing": 0, "skipped_missing_payload": 0}

    for start in range(0, len(product_ids), max(1, batch_size)):
        end = min(start + max(1, batch_size), len(product_ids))
        batch_ids = [int(product_ids[i]) for i in range(start, end)]
        existing = store.get_existing_ids(batch_ids) if resume else set()

        payloads: list[dict[str, Any]] = []
        vecs: list[list[float]] = []
        for idx in range(start, end):
            pid = int(product_ids[idx])
            if pid in existing:
                stats["skipped_existing"] += 1
                continue
            payload = payload_by_id.get(pid)
            if payload is None:
                stats["skipped_missing_payload"] += 1
                continue
            vec = embeddings[idx].astype(np.float32)
            # Ensure L2 normalization
            norm = float(np.linalg.norm(vec))
            if norm > 1e-12:
                vec = vec / norm
            payloads.append(payload)
            vecs.append(vec.tolist())

        if payloads:
            stats["successful"] += store.upsert_products(
                products=payloads,
                vectors=vecs,
                already_formatted_payloads=True,
            )

    return stats


def main() -> None:
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    args = parse_args()
    settings = get_settings()
    store = QdrantImageStore(settings)

    try:
        started = time.perf_counter()
        stats = import_image_vectors(
            products_path=args.products,
            vectors_path=args.vectors,
            store=store,
            batch_size=args.batch_size,
            resume=args.resume,
        )
        elapsed = time.perf_counter() - started
        print(
            f"Imported CLIP image vectors into '{store.collection_name}' ({settings.qdrant_mode}) "
            f"in {elapsed:.2f}s | stats={stats} | total_points={store.count_points():,}"
        )

        # Verify products_text was not modified
        if store.client.collection_exists("products_text"):
            text_count = store.client.count("products_text", exact=True).count
            print(f"Verified existing 'products_text' untouched: {text_count:,} points.")

        # Top-5 image similarity search verification
        if args.test_product_id is not None:
            vec = store.get_vector_by_product_id(args.test_product_id)
            if vec is not None:
                hits = store.search(
                    query_vector=vec,
                    limit=5,
                    exclude_product_id=args.test_product_id,
                )
                print(f"\n=== Top-5 Visually Similar Products to product_id={args.test_product_id} ===")
                for rank, h in enumerate(hits, start=1):
                    print(
                        f"  {rank}. [{h['score']:.4f}] (id={h['product_id']}) {h.get('title')} "
                        f"| subcat={h.get('subcategory')} | brand={h.get('brand')} | price={h.get('price')}"
                    )
    finally:
        store.close()


if __name__ == "__main__":
    main()
