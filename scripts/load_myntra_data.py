"""
Load Myntra Fashion metadata exported by scripts/kaggle_export_myntra.py
into PostgreSQL (savi_db) -- storing remote image URLs only (no local images).

Usage:
    # 1) Quickly test whether a sample of 50 image URLs actually work before loading:
    python -m scripts.load_myntra_data --verify-sample 50

    # 2) Load all products; existing product rows/images/raw features are preserved,
    # while categories and structured attributes are safely synchronized:
    python -m scripts.load_myntra_data

    # 3) Load while verifying every image URL (keeps only working URLs):
    python -m scripts.load_myntra_data --verify-urls --drop-broken-products --limit 5000
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

import requests

from database.db_connection import get_connection


DEFAULT_DATASET_PATH = Path("data/raw/myntra_fashion_metadata.jsonl")
SOURCE_NAME = "Myntra"
DOMAIN_NAME = "Fashion"
BATCH_SIZE = 500
PROGRESS_INTERVAL = 5000
URL_TIMEOUT_SECONDS = 8
URL_WORKERS = 20


def check_image_url(url: str, session: requests.Session | None = None) -> tuple[str, bool]:
    """
    Verify that a remote image URL returns HTTP 200 and actually serves an image.
    Tries HEAD first (no image body downloaded); falls back to streamed GET if HEAD is blocked.
    Returns (working_url, is_working).
    """
    client = session or requests
    headers = {"User-Agent": "Mozilla/5.0"}

    # Try original URL first; if http fails, also try https
    candidates = [url]
    if url.startswith("http://"):
        candidates.append("https://" + url[len("http://"):])

    for candidate in candidates:
        try:
            resp = client.head(candidate, headers=headers, timeout=URL_TIMEOUT_SECONDS, allow_redirects=True)
            if resp.status_code == 200 and resp.headers.get("Content-Type", "").lower().startswith("image/"):
                return candidate, True

            # Some CDNs block HEAD (403/405); verify headers with a streamed GET without downloading body
            if resp.status_code in {403, 405, 400}:
                with client.get(
                    candidate, headers=headers, timeout=URL_TIMEOUT_SECONDS, stream=True, allow_redirects=True
                ) as get_resp:
                    if get_resp.status_code == 200 and get_resp.headers.get("Content-Type", "").lower().startswith("image/"):
                        return candidate, True
        except requests.RequestException:
            continue

    return url, False


def verify_url_batch(urls: list[str]) -> dict[str, tuple[str, bool]]:
    """Verify a list of unique URLs concurrently without downloading image bodies."""
    unique_urls = list(dict.fromkeys(urls))
    results: dict[str, tuple[str, bool]] = {}

    with requests.Session() as session:
        with ThreadPoolExecutor(max_workers=URL_WORKERS) as pool:
            for orig_url, outcome in zip(
                unique_urls,
                pool.map(lambda u: check_image_url(u, session), unique_urls),
            ):
                results[orig_url] = outcome

    return results


def verify_sample(dataset_path: Path, sample_size: int = 50):
    """Test a sample of primary image URLs from the JSONL and print a health report."""
    if not dataset_path.is_file():
        raise FileNotFoundError(f"Metadata file not found: {dataset_path}")

    sample_urls: list[str] = []
    with dataset_path.open("r", encoding="utf-8") as f:
        for line in f:
            if len(sample_urls) >= sample_size:
                break
            if not line.strip():
                continue
            record = json.loads(line)
            images = record.get("images") or []
            if images:
                url = images[0].get("url") if isinstance(images[0], dict) else images[0]
                if url:
                    sample_urls.append(url)

    print(f"Testing {len(sample_urls)} primary image URLs...")
    results = verify_url_batch(sample_urls)
    working = sum(1 for _, ok in results.values() if ok)
    broken = len(results) - working
    pct = (working / len(results) * 100) if results else 0.0

    print(f"Working: {working}/{len(results)} ({pct:.1f}%) | Broken: {broken}")
    for orig, (resolved, ok) in list(results.items())[:5]:
        status = "OK" if ok else "BROKEN"
        print(f"  [{status}] {resolved}")


def clean_text(value) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"none", "null", "nan"}:
        return None
    return text


def parse_price(value) -> Decimal | None:
    if value is None:
        return None
    try:
        num = Decimal(str(value).strip())
        if not num.is_finite() or num < 0:
            return None
        return num
    except (InvalidOperation, ValueError, TypeError):
        return None


def get_domain_id(cur) -> int:
    cur.execute(
        "SELECT domain_id FROM domains WHERE LOWER(domain_name) = LOWER(%s);",
        (DOMAIN_NAME,),
    )
    row = cur.fetchone()
    if row:
        return row[0]

    cur.execute(
        "INSERT INTO domains (domain_name) VALUES (%s) RETURNING domain_id;",
        (DOMAIN_NAME,),
    )
    return cur.fetchone()[0]


def get_or_create_category(
    cur,
    domain_id: int,
    category_name: str,
    parent_category_id: int | None,
    cache: dict[tuple[int | None, str], int],
) -> int:
    key = (parent_category_id, category_name.lower())
    if key in cache:
        return cache[key]

    if parent_category_id is None:
        cur.execute(
            """
            SELECT category_id
            FROM categories
            WHERE domain_id = %s
              AND parent_category_id IS NULL
              AND LOWER(category_name) = LOWER(%s);
            """,
            (domain_id, category_name),
        )
    else:
        cur.execute(
            """
            SELECT category_id
            FROM categories
            WHERE domain_id = %s
              AND parent_category_id = %s
              AND LOWER(category_name) = LOWER(%s);
            """,
            (domain_id, parent_category_id, category_name),
        )

    row = cur.fetchone()
    if row:
        category_id = row[0]
    else:
        cur.execute(
            """
            INSERT INTO categories (domain_id, parent_category_id, category_name)
            VALUES (%s, %s, %s)
            RETURNING category_id;
            """,
            (domain_id, parent_category_id, category_name),
        )
        category_id = cur.fetchone()[0]

    cache[key] = category_id
    return category_id


def get_or_create_product(cur, record: dict, domain_id: int) -> tuple[int | None, bool]:
    """Insert a product only if it does not exist; never overwrite existing product data."""
    source_product_id = clean_text(record.get("source_product_id"))
    title = clean_text(record.get("title"))
    if not source_product_id or not title:
        return None, False

    price = parse_price(record.get("price"))
    currency = clean_text(record.get("currency")) or "INR"
    description = clean_text(record.get("description"))
    brand = clean_text(record.get("brand"))

    cur.execute(
        """
        INSERT INTO products (
            source_product_id, source, title, domain_id,
            price, currency, description, brand
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (source, source_product_id) DO NOTHING
        RETURNING product_id;
        """,
        (source_product_id, SOURCE_NAME, title, domain_id,
         price, currency, description, brand),
    )
    row = cur.fetchone()
    if row:
        return row[0], True

    cur.execute(
        """
        SELECT product_id
        FROM products
        WHERE source = %s AND source_product_id = %s;
        """,
        (SOURCE_NAME, source_product_id),
    )
    existing = cur.fetchone()
    return (existing[0], False) if existing else (None, False)


def save_categories(
    cur,
    product_id: int,
    domain_id: int,
    record: dict,
    category_cache: dict[tuple[int | None, str], int],
):
    """Save Myntra's master_category > sub_category > article_type hierarchy."""
    levels = [
        clean_text(record.get("master_category")),
        clean_text(record.get("sub_category")),
        clean_text(record.get("article_type")),
    ]

    # Rebuild only this product's category links. Category rows themselves are reused.
    cur.execute("DELETE FROM product_categories WHERE product_id = %s;", (product_id,))

    parent_id = None
    linked_ids = []
    for name in levels:
        # Do not invent a missing parent. If a level is absent, stop the path here.
        if not name:
            break
        category_id = get_or_create_category(
            cur, domain_id, name, parent_id, category_cache
        )
        linked_ids.append(category_id)
        parent_id = category_id

    if linked_ids:
        cur.executemany(
            """
            INSERT INTO product_categories (product_id, category_id)
            VALUES (%s, %s)
            ON CONFLICT (product_id, category_id) DO NOTHING;
            """,
            [(product_id, category_id) for category_id in linked_ids],
        )


def extract_record_urls(record: dict) -> list[str]:
    urls: list[str] = []
    seen: set[str] = set()
    for img in record.get("images") or []:
        url = clean_text(img.get("url") if isinstance(img, dict) else img)
        if url and url not in seen:
            seen.add(url)
            urls.append(url)
    return urls


def save_images(cur, product_id: int, urls: list[str]):
    cur.execute("DELETE FROM product_images WHERE product_id = %s;", (product_id,))

    rows = [(product_id, url, idx == 0) for idx, url in enumerate(urls)]
    if rows:
        cur.executemany(
            """
            INSERT INTO product_images (product_id, image_url, is_primary)
            VALUES (%s, %s, %s);
            """,
            rows,
        )


def save_features(cur, product_id: int, record: dict):
    """Store extra Fashion metadata (gender, color, usage, sizes, attributes) in product_features."""
    cur.execute("DELETE FROM product_features WHERE product_id = %s;", (product_id,))

    features: list[str] = []
    for label, key in (
        ("Gender", "gender"),
        ("Age Group", "age_group"),
        ("Color", "color"),
        ("Secondary Color", "secondary_color"),
        ("Usage", "usage"),
        ("Season", "season"),
        ("Year", "year"),
    ):
        val = clean_text(record.get(key))
        if val:
            features.append(f"{label}: {val}")

    sizes = record.get("sizes")
    if isinstance(sizes, list) and sizes:
        features.append("Sizes: " + ", ".join(str(s) for s in sizes))

    attrs = record.get("attributes")
    if isinstance(attrs, dict):
        for k, v in attrs.items():
            k_clean, v_clean = clean_text(k), clean_text(v)
            if k_clean and v_clean:
                features.append(f"{k_clean}: {v_clean}")

    if features:
        cur.executemany(
            """
            INSERT INTO product_features (product_id, feature_text, feature_order)
            VALUES (%s, %s, %s);
            """,
            [(product_id, text, idx) for idx, text in enumerate(features)],
        )


def get_valid_value(value) -> str | None:
    """Clean a value and treat dataset placeholders as missing."""
    value = clean_text(value)
    if value and value.casefold() in {
        "na", "n/a", "none", "null", "nan", "unknown", "not available"
    }:
        return None
    return value


def get_attribute_value(attributes: dict, *keys: str) -> str | None:
    """Get an attribute value using case-insensitive keys."""
    normalized = {str(key).strip().casefold(): value for key, value in attributes.items()}
    for key in keys:
        value = get_valid_value(normalized.get(key.strip().casefold()))
        if value:
            return value
    return None


def save_structured_attributes(cur, product_id: int, record: dict):
    """Save color, size, gender, style and material in normalized tables."""
    attributes = record.get("attributes")
    if not isinstance(attributes, dict):
        attributes = {}

    # Colors: preserve primary and secondary roles.
    colors = [
        ("Primary", get_valid_value(record.get("color"))),
        ("Secondary", get_valid_value(record.get("secondary_color"))),
    ]
    for role, color in colors:
        if color:
            cur.execute(
                """
                INSERT INTO product_colors (product_id, color, color_role)
                VALUES (%s, %s, %s)
                ON CONFLICT (product_id, color, color_role) DO NOTHING;
                """,
                (product_id, color, role),
            )

    # Sizes are multi-valued.
    raw_sizes = record.get("sizes")
    if isinstance(raw_sizes, (list, tuple, set)):
        for raw_size in raw_sizes:
            size = get_valid_value(raw_size)
            if size:
                cur.execute(
                    """
                    INSERT INTO product_sizes (product_id, size)
                    VALUES (%s, %s)
                    ON CONFLICT (product_id, size) DO NOTHING;
                    """,
                    (product_id, size),
                )

    gender = get_valid_value(record.get("gender"))
    # Myntra's Usage is the closest available general style field.
    style = (
        get_attribute_value(attributes, "Style")
        or get_valid_value(record.get("usage"))
    )
    material = get_attribute_value(
        attributes, "Material", "Fabric", "Sole Material"
    )

    cur.execute(
        """
        INSERT INTO product_attributes (product_id, gender, style, material)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (product_id) DO UPDATE SET
            gender = COALESCE(EXCLUDED.gender, product_attributes.gender),
            style = COALESCE(EXCLUDED.style, product_attributes.style),
            material = COALESCE(EXCLUDED.material, product_attributes.material);
        """,
        (product_id, gender, style, material),
    )


def flush_batch(
    cur,
    conn,
    domain_id: int,
    batch: list[dict],
    category_cache: dict[tuple[int | None, str], int],
    verify_urls: bool,
    drop_broken_products: bool,
) -> tuple[int, int, int, int]:
    """Process and commit one batch of records, optionally verifying image URLs concurrently."""
    url_results: dict[str, tuple[str, bool]] = {}
    if verify_urls:
        all_urls = [u for rec in batch for u in extract_record_urls(rec)]
        url_results = verify_url_batch(all_urls)

    loaded = 0
    skipped = 0
    working_imgs = 0
    broken_imgs = 0

    for record in batch:
        raw_urls = extract_record_urls(record)
        if verify_urls:
            valid_urls: list[str] = []
            for u in raw_urls:
                resolved, ok = url_results.get(u, (u, False))
                if ok:
                    valid_urls.append(resolved)
                    working_imgs += 1
                else:
                    broken_imgs += 1
            if drop_broken_products and not valid_urls:
                skipped += 1
                continue
        else:
            valid_urls = raw_urls

        product_id, is_new = get_or_create_product(cur, record, domain_id)
        if product_id is None:
            skipped += 1
            continue

        # Categories and structured attributes are maintained for both new and
        # existing products. Existing product rows, images and raw features are
        # deliberately left untouched on reruns.
        save_categories(cur, product_id, domain_id, record, category_cache)
        save_structured_attributes(cur, product_id, record)

        if is_new:
            save_images(cur, product_id, valid_urls)
            save_features(cur, product_id, record)

        loaded += 1

    conn.commit()
    return loaded, skipped, working_imgs, broken_imgs


def load_myntra_data(
    dataset_path: Path,
    limit: int | None = None,
    verify_urls: bool = False,
    drop_broken_products: bool = False,
):
    if not dataset_path.is_file():
        raise FileNotFoundError(
            f"Metadata file not found: {dataset_path}\n"
            "Run scripts/kaggle_export_myntra.py on Kaggle first and place the exported "
            "myntra_fashion_metadata.jsonl in data/raw/."
        )

    conn = get_connection()
    loaded = 0
    skipped = 0
    total_working_imgs = 0
    total_broken_imgs = 0
    category_cache: dict[tuple[int | None, str], int] = {}
    batch: list[dict] = []

    try:
        with conn.cursor() as cur:
            domain_id = get_domain_id(cur)

            with dataset_path.open("r", encoding="utf-8") as f:
                for line_no, line in enumerate(f, start=1):
                    if limit is not None and (loaded + len(batch)) >= limit:
                        break
                    if not line.strip():
                        continue

                    try:
                        batch.append(json.loads(line))
                    except json.JSONDecodeError as err:
                        skipped += 1
                        print(f"Skipped line {line_no}: {err}", flush=True)
                        continue

                    if len(batch) >= BATCH_SIZE:
                        b_loaded, b_skipped, b_ok, b_bad = flush_batch(
                            cur, conn, domain_id, batch, category_cache, verify_urls, drop_broken_products
                        )
                        loaded += b_loaded
                        skipped += b_skipped
                        total_working_imgs += b_ok
                        total_broken_imgs += b_bad
                        batch.clear()

                        if loaded % PROGRESS_INTERVAL < BATCH_SIZE:
                            extra = (
                                f" | Working URLs: {total_working_imgs:,} | Broken URLs: {total_broken_imgs:,}"
                                if verify_urls
                                else ""
                            )
                            print(f"Loaded {loaded:,} products (skipped {skipped:,}){extra}", flush=True)

            if batch:
                b_loaded, b_skipped, b_ok, b_bad = flush_batch(
                    cur, conn, domain_id, batch, category_cache, verify_urls, drop_broken_products
                )
                loaded += b_loaded
                skipped += b_skipped
                total_working_imgs += b_ok
                total_broken_imgs += b_bad

        print(f"\nCompleted! Processed {loaded:,} Myntra products (skipped {skipped:,}) with remote image URLs.")
        if verify_urls:
            print(f"Verified image URLs -> Working: {total_working_imgs:,} | Broken: {total_broken_imgs:,}")

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Load Myntra Fashion JSONL metadata into PostgreSQL.")
    parser.add_argument("--input", type=Path, default=DEFAULT_DATASET_PATH, help="Path to exported JSONL file.")
    parser.add_argument("--limit", type=int, default=None, help="Optional max number of products to load.")
    parser.add_argument(
        "--verify-sample",
        type=int,
        default=None,
        help="Test N primary image URLs from the file and exit (does not write to DB).",
    )
    parser.add_argument(
        "--verify-urls",
        action="store_true",
        help="Check every image URL (HEAD/streamed GET) and store only verified working URLs.",
    )
    parser.add_argument(
        "--drop-broken-products",
        action="store_true",
        help="When --verify-urls is set, skip products that have zero working image URLs.",
    )
    args = parser.parse_args()

    if args.verify_sample is not None:
        verify_sample(args.input, sample_size=args.verify_sample)
        return

    load_myntra_data(
        args.input,
        limit=args.limit,
        verify_urls=args.verify_urls,
        drop_broken_products=args.drop_broken_products,
    )


if __name__ == "__main__":
    main()
