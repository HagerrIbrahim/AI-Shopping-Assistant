from collections.abc import Iterator
from typing import Any

import psycopg

from app.core.config import Settings

_EMPTY_SENTINELS = {"none", "null", "nan", "n/a", ""}


def _clean_str(value: Any) -> str | None:
    if value is None:
        return None
    text = " ".join(str(value).split()).strip()
    return None if text.lower() in _EMPTY_SENTINELS else text


def _clean_list(values: Any) -> list[str]:
    if not values:
        return []
    seen: set[str] = set()
    result: list[str] = []
    for item in values:
        cleaned = _clean_str(item)
        if cleaned and cleaned.lower() not in seen:
            seen.add(cleaned.lower())
            result.append(cleaned)
    return result


def build_image_qdrant_payload(product: dict[str, Any]) -> dict[str, Any]:
    """Build complete product payload stored alongside each CLIP image vector."""
    price = product.get("price")
    rating = product.get("rating")
    rating_count = product.get("rating_count")
    categories = _clean_list(product.get("categories"))
    category = _clean_str(product.get("category")) or (categories[0] if categories else None)
    subcategory = _clean_str(product.get("subcategory"))
    if subcategory is None and len(categories) > 1:
        subcategory = categories[-1]

    return {
        "product_id": int(product["product_id"]),
        "title": _clean_str(product.get("title")) or "",
        "domain": _clean_str(product.get("domain")),
        "category": category,
        "subcategory": subcategory,
        "categories": categories,
        "brand": _clean_str(product.get("brand")),
        "description": _clean_str(product.get("description")),
        "price": float(price) if price is not None else None,
        "currency": _clean_str(product.get("currency")) or "EGP",
        "rating": float(rating) if rating is not None else None,
        "rating_count": int(rating_count) if rating_count is not None else 0,
        "image_url": _clean_str(product.get("image_url")),
        "colors": _clean_list(product.get("colors")),
        "sizes": _clean_list(product.get("sizes")),
        "gender": _clean_str(product.get("gender")),
        "style": _clean_str(product.get("style")),
        "material": _clean_str(product.get("material")),
    }


class PostgresImageProductRepository:
    """Read-only PostgreSQL loader fetching products and primary image URLs in batches."""

    def __init__(self, settings: Settings):
        self.settings = settings

    def _connect(self) -> psycopg.Connection:
        return psycopg.connect(
            dbname=self.settings.db_name,
            user=self.settings.db_user,
            password=self.settings.db_password,
            host=self.settings.db_host,
            port=self.settings.db_port,
        )

    def iter_product_batches(
        self,
        batch_size: int = 200,
        limit: int | None = None,
        min_product_id: int = 0,
    ) -> Iterator[list[dict[str, Any]]]:
        """Yield products with complete metadata and primary image_url (never mutates DB)."""
        query = """
            SELECT
                p.product_id,
                p.title,
                d.domain_name,
                p.price,
                p.currency,
                p.average_rating,
                p.rating_count,
                p.description,
                p.brand,
                pa.gender,
                pa.style,
                pa.material,
                img.image_url,
                COALESCE(cat.root_category, cat.all_categories[1]) AS category,
                cat.leaf_category AS subcategory,
                COALESCE(cat.all_categories, ARRAY[]::text[]) AS categories,
                COALESCE(col.colors, ARRAY[]::text[]) AS colors,
                COALESCE(sz.sizes, ARRAY[]::text[]) AS sizes
            FROM products p
            JOIN domains d ON d.domain_id = p.domain_id
            LEFT JOIN product_attributes pa ON pa.product_id = p.product_id
            LEFT JOIN LATERAL (
                SELECT pi.image_url
                FROM product_images pi
                WHERE pi.product_id = p.product_id
                ORDER BY pi.is_primary DESC, pi.image_id ASC
                LIMIT 1
            ) img ON TRUE
            LEFT JOIN LATERAL (
                SELECT
                    ARRAY_AGG(c.category_name ORDER BY c.parent_category_id NULLS FIRST, c.category_id) AS all_categories,
                    (ARRAY_AGG(c.category_name ORDER BY c.category_id) FILTER (WHERE c.parent_category_id IS NULL))[1] AS root_category,
                    (ARRAY_AGG(c.category_name ORDER BY c.category_id DESC) FILTER (WHERE c.parent_category_id IS NOT NULL))[1] AS leaf_category
                FROM product_categories pc
                JOIN categories c ON c.category_id = pc.category_id
                WHERE pc.product_id = p.product_id
            ) cat ON TRUE
            LEFT JOIN LATERAL (
                SELECT ARRAY_AGG(pc.color ORDER BY pc.color_role ASC, pc.color_id ASC) AS colors
                FROM product_colors pc
                WHERE pc.product_id = p.product_id
            ) col ON TRUE
            LEFT JOIN LATERAL (
                SELECT ARRAY_AGG(ps.size ORDER BY ps.size_id ASC) AS sizes
                FROM product_sizes ps
                WHERE ps.product_id = p.product_id
            ) sz ON TRUE
            WHERE p.product_id > %s
            ORDER BY p.product_id ASC
            LIMIT %s;
        """

        last_id = min_product_id
        yielded = 0

        with self._connect() as conn, conn.cursor() as cur:
            while True:
                remaining = (limit - yielded) if limit is not None else batch_size
                if remaining <= 0:
                    break
                fetch_size = min(batch_size, remaining)

                cur.execute(query, (last_id, fetch_size))
                rows = cur.fetchall()
                if not rows:
                    break

                batch: list[dict[str, Any]] = []
                for row in rows:
                    batch.append(
                        {
                            "product_id": int(row[0]),
                            "title": row[1],
                            "domain": row[2],
                            "price": float(row[3]) if row[3] is not None else None,
                            "currency": row[4],
                            "rating": float(row[5]) if row[5] is not None else None,
                            "rating_count": int(row[6]) if row[6] is not None else 0,
                            "description": row[7],
                            "brand": row[8],
                            "gender": row[9],
                            "style": row[10],
                            "material": row[11],
                            "image_url": row[12],
                            "category": row[13],
                            "subcategory": row[14],
                            "categories": list(row[15]) if row[15] else [],
                            "colors": list(row[16]) if row[16] else [],
                            "sizes": list(row[17]) if row[17] else [],
                        }
                    )

                last_id = batch[-1]["product_id"]
                yielded += len(batch)
                yield batch
