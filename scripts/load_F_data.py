import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from database.db_connection import get_connection


# ==========================================
# CONFIGURATION
# ==========================================

DATASET_PATH = (
    r"C:\Users\DELL\OneDrive\Belgeler\GitHub"
       r"\AI-Shopping-Assistant\data\raw\meta_Amazon_Fashion.jsonl"
)

SOURCE_NAME = "Amazon"
DOMAIN_NAME = "Fashion"

# Load the entire dataset.
LIMIT = None

# Commit after every 500 successfully processed products.
BATCH_SIZE = 500

# Print progress after every 5,000 products.
PROGRESS_INTERVAL = 5000


# ==========================================
# GENERAL HELPERS
# ==========================================

def clean_text(value):
    """Convert strings or lists of strings into clean text."""
    if value is None:
        return None

    if isinstance(value, list):
        parts = [clean_text(item) for item in value]
        parts = [part for part in parts if part]
        return " ".join(parts) if parts else None

    if isinstance(value, dict):
        return None

    text = str(value).strip()

    if not text or text.lower() in {"none", "null", "nan"}:
        return None

    return text


def parse_decimal(value):
    """Convert a numeric value into Decimal safely."""
    if value is None:
        return None

    try:
        if isinstance(value, str):
            value = value.strip()
            value = re.sub(r"[$,]", "", value)

        number = Decimal(str(value))

        if not number.is_finite():
            return None

        return number

    except (InvalidOperation, ValueError, TypeError):
        return None


def parse_price(value):
    price = parse_decimal(value)

    if price is None or price < 0:
        return None

    return price


def parse_rating(value):
    rating = parse_decimal(value)

    if rating is None or not (0 <= rating <= 5):
        return None

    return rating


def parse_integer(value):
    try:
        if value is None:
            return 0

        return max(0, int(float(value)))

    except (ValueError, TypeError, OverflowError):
        return 0


# ==========================================
# DOMAIN
# ==========================================

def get_domain_id(cur):
    cur.execute(
        """
        SELECT domain_id
        FROM domains
        WHERE LOWER(domain_name) = LOWER(%s);
        """,
        (DOMAIN_NAME,)
    )

    result = cur.fetchone()

    if result:
        return result[0]

    cur.execute(
        """
        INSERT INTO domains (domain_name)
        VALUES (%s)
        RETURNING domain_id;
        """,
        (DOMAIN_NAME,)
    )

    return cur.fetchone()[0]


# ==========================================
# BRAND EXTRACTION
# ==========================================

def extract_brand(details):
    """
    Extract brand only when an explicit brand field exists.
    The store field is saved separately as seller.
    """
    if not isinstance(details, dict):
        return None

    possible_keys = (
        "Brand",
        "brand",
        "Brand Name",
        "brand name"
    )

    for key in possible_keys:
        value = clean_text(details.get(key))

        if value:
            return value

    return None


# ==========================================
# PRODUCT INSERTION / UPDATE
# ==========================================

def insert_or_update_product(cur, product, domain_id):
    source_product_id = clean_text(product.get("parent_asin"))
    title = clean_text(product.get("title"))

    if not source_product_id or not title:
        return None

    details = product.get("details")
    if not isinstance(details, dict):
        details = {}

    price = parse_price(product.get("price"))
    rating = parse_rating(product.get("average_rating"))
    rating_count = parse_integer(product.get("rating_number"))

    description = clean_text(product.get("description"))
    brand = extract_brand(details)
    seller = clean_text(product.get("store"))

    cur.execute(
        """
        INSERT INTO products (
            source_product_id,
            source,
            title,
            domain_id,
            price,
            currency,
            average_rating,
            rating_count,
            description,
            brand,
            seller
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)

        ON CONFLICT (source, source_product_id)
        DO UPDATE SET
            title = EXCLUDED.title,
            domain_id = EXCLUDED.domain_id,
            price = EXCLUDED.price,
            currency = EXCLUDED.currency,
            average_rating = EXCLUDED.average_rating,
            rating_count = EXCLUDED.rating_count,
            description = EXCLUDED.description,
            brand = EXCLUDED.brand,
            seller = EXCLUDED.seller

        RETURNING product_id;
        """,
        (
            source_product_id,
            SOURCE_NAME,
            title,
            domain_id,
            price,
            None,  # The dataset does not explicitly provide currency.
            rating,
            rating_count,
            description,
            brand,
            seller
        )
    )

    result = cur.fetchone()
    return result[0] if result else None


# ==========================================
# PREPARE RELATED DATA
# ==========================================

def prepare_features(product_id, features):
    rows = []

    if not isinstance(features, list):
        return rows

    for order, feature in enumerate(features):
        feature_text = clean_text(feature)

        if feature_text:
            rows.append((product_id, feature_text, order))

    return rows


def get_image_url(image):
    """Choose the best available image URL."""
    if isinstance(image, str):
        return clean_text(image)

    if not isinstance(image, dict):
        return None

    for key in ("hi_res", "large", "thumb"):
        url = clean_text(image.get(key))

        if url:
            return url

    return None


def prepare_images(product_id, images):
    rows = []

    if not isinstance(images, list):
        return rows

    seen_urls = set()
    valid_images = []

    for image in images:
        image_url = get_image_url(image)

        if not image_url or image_url in seen_urls:
            continue

        seen_urls.add(image_url)

        is_main = (
            isinstance(image, dict)
            and str(image.get("variant", "")).upper() == "MAIN"
        )

        valid_images.append((image_url, is_main))

    if not valid_images:
        return rows

    # Prefer the dataset's MAIN image; otherwise use the first image.
    primary_index = 0

    for index, (_, is_main) in enumerate(valid_images):
        if is_main:
            primary_index = index
            break

    for index, (image_url, _) in enumerate(valid_images):
        rows.append(
            (product_id, image_url, index == primary_index)
        )

    return rows


def prepare_videos(product_id, videos):
    rows = []

    if not isinstance(videos, list):
        return rows

    seen_urls = set()

    for video in videos:
        if not isinstance(video, dict):
            continue

        video_url = clean_text(video.get("url"))

        if not video_url or video_url in seen_urls:
            continue

        seen_urls.add(video_url)
        video_title = clean_text(video.get("title"))

        rows.append((product_id, video_title, video_url))

    return rows


# ==========================================
# SAVE RELATED DATA IN BATCHES
# ==========================================

def clear_product_related_data(cur, product_id):
    """
    Remove old child rows before reloading them.
    Categories are intentionally not processed here.
    """
    cur.execute(
        "DELETE FROM product_images WHERE product_id = %s;",
        (product_id,)
    )

    cur.execute(
        "DELETE FROM product_features WHERE product_id = %s;",
        (product_id,)
    )

    cur.execute(
        "DELETE FROM product_videos WHERE product_id = %s;",
        (product_id,)
    )


def save_related_data(cur, product_id, product):
    clear_product_related_data(cur, product_id)

    feature_rows = prepare_features(
        product_id,
        product.get("features")
    )

    image_rows = prepare_images(
        product_id,
        product.get("images")
    )

    video_rows = prepare_videos(
        product_id,
        product.get("videos")
    )

    if feature_rows:
        cur.executemany(
            """
            INSERT INTO product_features (
                product_id,
                feature_text,
                feature_order
            )
            VALUES (%s, %s, %s);
            """,
            feature_rows
        )

    if image_rows:
        cur.executemany(
            """
            INSERT INTO product_images (
                product_id,
                image_url,
                is_primary
            )
            VALUES (%s, %s, %s);
            """,
            image_rows
        )

    if video_rows:
        cur.executemany(
            """
            INSERT INTO product_videos (
                product_id,
                video_title,
                video_url
            )
            VALUES (%s, %s, %s);
            """,
            video_rows
        )


# ==========================================
# LOAD DATASET
# ==========================================

def load_data():
    dataset_path = Path(DATASET_PATH)

    if not dataset_path.is_file():
        raise FileNotFoundError(
            f"Dataset file was not found:\n{dataset_path}"
        )

    conn = get_connection()

    loaded_count = 0
    skipped_count = 0
    committed_count = 0
    seen_source_ids = set()

    try:
        with conn.cursor() as cur:
            domain_id = get_domain_id(cur)

            with dataset_path.open("r", encoding="utf-8") as file:
                for line_number, line in enumerate(file, start=1):

                    if LIMIT is not None and loaded_count >= LIMIT:
                        break

                    if not line.strip():
                        continue

                    try:
                        product = json.loads(line)

                        if not isinstance(product, dict):
                            skipped_count += 1
                            continue

                        source_product_id = clean_text(
                            product.get("parent_asin")
                        )

                        title = clean_text(product.get("title"))

                        if not source_product_id or not title:
                            skipped_count += 1
                            continue

                        # Avoid duplicate parent_asin values in this run.
                        if source_product_id in seen_source_ids:
                            skipped_count += 1
                            continue

                        product_id = insert_or_update_product(
                            cur,
                            product,
                            domain_id
                        )

                        if product_id is None:
                            skipped_count += 1
                            continue

                        save_related_data(cur, product_id, product)

                        seen_source_ids.add(source_product_id)
                        loaded_count += 1

                        # Commit every BATCH_SIZE successfully loaded products.
                        if loaded_count % BATCH_SIZE == 0:
                            conn.commit()
                            committed_count = loaded_count

                        # Print progress periodically, not for every product.
                        if loaded_count % PROGRESS_INTERVAL == 0:
                            print(
                                f"Processed {loaded_count:,} products | "
                                f"Skipped: {skipped_count:,} | "
                                f"Committed: {committed_count:,}",
                                flush=True
                            )

                    except (json.JSONDecodeError, TypeError, ValueError) as error:
                        skipped_count += 1
                        print(
                            f"Skipped invalid record at line "
                            f"{line_number}: {error}",
                            flush=True
                        )

                    except Exception as error:
                        raise RuntimeError(
                            f"Error processing line {line_number}: {error}"
                        ) from error

            # Commit the final partial batch.
            conn.commit()
            committed_count = loaded_count

        print("\n========================================")
        print("DATA LOADING COMPLETED")
        print("========================================")
        print(f"Products processed: {loaded_count:,}")
        print(f"Records skipped: {skipped_count:,}")
        print(f"Products committed: {committed_count:,}")
        print("Categories: not modified by this loader")
        print("========================================")

    except KeyboardInterrupt:
        # Previously committed batches remain saved.
        # Only the current uncommitted batch is rolled back.
        conn.rollback()
        print("\nLoading interrupted by user.")
        print(
            f"Committed products remain saved: {committed_count:,}"
        )
        print(
            "The current uncommitted batch was rolled back. "
            "Run the loader again to continue; existing products "
            "will be updated instead of duplicated."
        )

    except Exception as error:
        conn.rollback()
        print(f"\nError loading dataset: {error}")
        print(
            f"Previously committed products remain saved: "
            f"{committed_count:,}"
        )
        print("Only the current uncommitted batch was rolled back.")
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    load_data()
