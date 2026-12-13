"""
Import pre-computed BGE-M3 vectors exported from Google Colab (.npz) together with
products_export.jsonl into Qdrant (local disk or remote) with ZERO PyTorch RAM usage.

Example (run from repo root with .venv activated):
    python services/retrieval-service/scripts/import_embeddings.py ^
        --products services/retrieval-service/exports/products_export.jsonl ^
        --vectors services/retrieval-service/exports/bge_m3_vectors.npz
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from qdrant_client import models

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.core.config import Settings, get_settings
from app.integrations.qdrant_store import QdrantProductStore

DEFAULT_PRODUCTS = SERVICE_ROOT / "exports" / "products_export.jsonl"
DEFAULT_VECTORS = SERVICE_ROOT / "exports" / "bge_m3_vectors.npz"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Upsert Colab-computed BGE-M3 embeddings (.npz) into Qdrant."
    )
    parser.add_argument("--products", type=Path, default=DEFAULT_PRODUCTS)
    parser.add_argument("--vectors", type=Path, default=DEFAULT_VECTORS)
    parser.add_argument("--batch-size", type=int, default=256)
    return parser.parse_args()


def import_embeddings_into_store(
    products_path: Path,
    vectors_path: Path,
    store: QdrantProductStore,
    batch_size: int = 256,
) -> int:
    """Load product payloads + .npz vectors and upsert into Qdrant in batches."""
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
            pid = int(row["product_id"])
            payload_by_id[pid] = row["payload"]

    data = np.load(vectors_path)
    product_ids = data["product_ids"]
    embeddings = data["embeddings"]

    if len(product_ids) != len(embeddings):
        raise ValueError("Mismatch between product_ids and embeddings lengths in .npz file.")

    store.ensure_collection()
    total_upserted = 0

    for start in range(0, len(product_ids), max(1, batch_size)):
        end = min(start + max(1, batch_size), len(product_ids))
        points: list[models.PointStruct] = []
        for idx in range(start, end):
            pid = int(product_ids[idx])
            payload = payload_by_id.get(pid)
            if payload is None:
                continue
            points.append(
                models.PointStruct(
                    id=pid,
                    vector=embeddings[idx].astype(np.float32).tolist(),
                    payload=payload,
                )
            )
        if points:
            store.client.upsert(
                collection_name=store.collection_name,
                points=points,
                wait=True,
            )
            total_upserted += len(points)

    return total_upserted


def main() -> None:
    args = parse_args()
    settings: Settings = get_settings()
    store = QdrantProductStore(settings)

    started = time.perf_counter()
    count = import_embeddings_into_store(
        products_path=args.products,
        vectors_path=args.vectors,
        store=store,
        batch_size=args.batch_size,
    )
    elapsed = time.perf_counter() - started
    print(
        f"Imported {count:,} BGE-M3 vectors into Qdrant collection '{store.collection_name}' "
        f"({settings.qdrant_mode}) in {elapsed:.2f}s. Total points: {store.count_points():,}."
    )


if __name__ == "__main__":
    main()
