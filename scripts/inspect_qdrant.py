"""
Inspect all collections, vector configs, counts, and sample points in your Qdrant store
(works with both QDRANT_MODE=local and QDRANT_MODE=remote).

Usage:
    python scripts/inspect_qdrant.py
    python scripts/inspect_qdrant.py --samples 5
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from qdrant_client import QdrantClient

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOCAL_PATH = REPO_ROOT / "services" / "retrieval-service" / "qdrant_data"


def main() -> None:
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Inspect collections and sample points in Qdrant.")
    parser.add_argument("--samples", type=int, default=3, help="Sample points to display per collection.")
    args = parser.parse_args()

    load_dotenv(REPO_ROOT / ".env")
    mode = os.getenv("QDRANT_MODE", "local").strip().lower()

    if mode == "remote":
        url = os.getenv("QDRANT_URL", "http://localhost:6333")
        api_key = os.getenv("QDRANT_API_KEY") or None
        print(f"Connecting to Qdrant server: {url}")
        client = QdrantClient(url=url, api_key=api_key)
    else:
        path = os.getenv("QDRANT_PATH") or str(DEFAULT_LOCAL_PATH)
        print(f"Opening local Qdrant storage: {path}")
        client = QdrantClient(path=path)

    try:
        collections = client.get_collections().collections
        print(f"\nFound {len(collections)} collection(s):")
        for col in collections:
            info = client.get_collection(col.name)
            count = client.count(col.name, exact=True).count
            vec_cfg = info.config.params.vectors
            print(f"\n============================================================")
            print(f"Collection : {col.name}")
            print(f"Points     : {count:,}")
            print(f"Vector size: {vec_cfg.size} | Distance: {vec_cfg.distance}")
            print("============================================================")

            points, _ = client.scroll(
                collection_name=col.name,
                limit=args.samples,
                with_payload=True,
                with_vectors=False,
            )
            for pt in points:
                p = pt.payload or {}
                summary = {
                    "id": pt.id,
                    "title": p.get("title"),
                    "category": p.get("category"),
                    "subcategory": p.get("subcategory"),
                    "brand": p.get("brand"),
                    "price": p.get("price"),
                    "currency": p.get("currency"),
                    "colors": p.get("colors"),
                    "image_url": p.get("image_url"),
                }
                print(json.dumps(summary, indent=2, ensure_ascii=False))
    finally:
        client.close()


if __name__ == "__main__":
    main()
