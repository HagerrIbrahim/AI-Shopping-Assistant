from collections.abc import Iterator
from typing import Any

import psycopg

from app.core.config import Settings


class PostgresProductRepository:
    """Reads normalized products and their joined attributes from PostgreSQL in batches."""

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

    def inspect_catalog(self) -> dict[str, Any]:
        """Return table counts and field completeness stats for quick dataset inspection."""
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    COUNT(description) FILTER (WHERE description IS NOT NULL AND TRIM(description) <> '') AS has_description,
                    COUNT(brand) FILTER (WHERE brand IS NOT NULL AND TRIM(brand) <> '') AS has_brand,
                    COUNT(price) FILTER (WHERE price IS NOT NULL) AS has_price,
                    COUNT(average_rating) FILTER (WHERE average_rating IS NOT NULL) AS has_rating
                FROM products;
                """
            )
            total, has_desc, has_brand, has_price, has_rating = cur.fetchone()

            cur.execute(
                """
                SELECT d.domain_name, COUNT(p.product_id)
                FROM domains d
                LEFT JOIN products p ON p.domain_id = d.domain_id
                GROUP BY d.domain_name
                ORDER BY d.domain_name;
                """
            )
            domains = {name: count for name, count in cur.fetchall()}

            cur.execute("SELECT COUNT(DISTINCT product_id) FROM product_images;")
            has_images = cur.fetchone()[0]

            cur.execute("SELECT COUNT(DISTINCT product_id) FROM product_categories;")
            has_categories = cur.fetchone()[0]

            return {
                "total_products": total,
                "has_description": has_desc,
                "has_brand": has_brand,
                "has_price": has_price,
                "has_rating": has_rating,
                "has_images": has_images,
                "has_categories": has_categories,
                "domains": domains,
            }

    def iter_product_batches(
        self,
        batch_size: int = 200,
        limit: int | None = None,
        min_product_id: int = 0,
    ) -> Iterator[list[dict[str, Any]]]:
        """
        Yield enriched product dicts in keyset-paginated batches ordered by product_id.
        Joins domains, categories, primary image, colors, sizes, attributes, and features.
        """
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
                COALESCE(sz.sizes, ARRAY[]::text[]) AS sizes,
                COALESCE(ft.features, ARRAY[]::text[]) AS features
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
            LEFT JOIN LATERAL (
                SELECT ARRAY_AGG(pf.feature_text ORDER BY pf.feature_order NULLS LAST, pf.feature_id ASC) AS features
                FROM product_features pf
                WHERE pf.product_id = p.product_id
            ) ft ON TRUE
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
                            "features": list(row[18]) if row[18] else [],
                        }
                    )

                last_id = batch[-1]["product_id"]
                yielded += len(batch)
                yield batch
