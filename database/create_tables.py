
from database.db_connection import get_connection


def create_tables():
    conn = get_connection()

    try:
        with conn.cursor() as cur:

            # ==========================================
            # 1. DOMAINS
            # ==========================================

            cur.execute("""
                CREATE TABLE IF NOT EXISTS domains (
                    domain_id BIGSERIAL PRIMARY KEY,
                    domain_name VARCHAR(100) UNIQUE NOT NULL
                );
            """)

            # ==========================================
            # 2. PRODUCTS
            # ==========================================

            cur.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    product_id BIGSERIAL PRIMARY KEY,

                    source_product_id TEXT,
                    source TEXT,

                    title TEXT NOT NULL,
                    domain_id BIGINT NOT NULL,

                    price NUMERIC(12, 2),
                    currency VARCHAR(10),

                    average_rating NUMERIC(3, 2),
                    rating_count INTEGER DEFAULT 0,

                    description TEXT,
                    brand TEXT,
                    seller TEXT,

                    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

                    CONSTRAINT fk_products_domain
                        FOREIGN KEY (domain_id)
                        REFERENCES domains(domain_id)
                        ON DELETE RESTRICT,

                    CONSTRAINT chk_product_price
                        CHECK (price IS NULL OR price >= 0),

                    CONSTRAINT chk_product_rating
                        CHECK (
                            average_rating IS NULL
                            OR average_rating BETWEEN 0 AND 5
                        ),

                    CONSTRAINT chk_product_rating_count
                        CHECK (rating_count >= 0),

                    CONSTRAINT uq_product_source
                        UNIQUE (source, source_product_id)
                );
            """)

            # ==========================================
            # 3. CATEGORIES
            # ==========================================

            cur.execute("""
                CREATE TABLE IF NOT EXISTS categories (
                    category_id BIGSERIAL PRIMARY KEY,

                    domain_id BIGINT NOT NULL,
                    parent_category_id BIGINT,

                    category_name VARCHAR(255) NOT NULL,

                    CONSTRAINT fk_category_domain
                        FOREIGN KEY (domain_id)
                        REFERENCES domains(domain_id)
                        ON DELETE RESTRICT,

                    CONSTRAINT fk_parent_category
                        FOREIGN KEY (parent_category_id)
                        REFERENCES categories(category_id)
                        ON DELETE CASCADE
                );
            """)

            # ==========================================
            # 3.1 CATEGORY MIGRATION
            # ==========================================
            # Remove the old constraint if it exists.
            # This also updates databases created using
            # the previous version of this file.

            cur.execute("""
                ALTER TABLE categories
                DROP CONSTRAINT IF EXISTS uq_category_per_domain;
            """)

            # Root categories:
            # A root category name must be unique
            # inside the same domain.

            cur.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS uq_root_category
                ON categories (domain_id, LOWER(category_name))
                WHERE parent_category_id IS NULL;
            """)

            # Child categories:
            # A child category name must be unique
            # under the same parent and domain.

            cur.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS uq_child_category
                ON categories (
                    domain_id,
                    parent_category_id,
                    LOWER(category_name)
                )
                WHERE parent_category_id IS NOT NULL;
            """)

            # ==========================================
            # 4. PRODUCT_CATEGORIES
            # Many-to-Many relationship
            # ==========================================

            cur.execute("""
                CREATE TABLE IF NOT EXISTS product_categories (
                    product_id BIGINT NOT NULL,
                    category_id BIGINT NOT NULL,

                    PRIMARY KEY (product_id, category_id),

                    FOREIGN KEY (product_id)
                        REFERENCES products(product_id)
                        ON DELETE CASCADE,

                    FOREIGN KEY (category_id)
                        REFERENCES categories(category_id)
                        ON DELETE CASCADE
                );
            """)

            # ==========================================
            # 5. PRODUCT_IMAGES
            # ==========================================

            cur.execute("""
                CREATE TABLE IF NOT EXISTS product_images (
                    image_id BIGSERIAL PRIMARY KEY,

                    product_id BIGINT NOT NULL,
                    image_url TEXT NOT NULL,

                    is_primary BOOLEAN DEFAULT FALSE,

                    FOREIGN KEY (product_id)
                        REFERENCES products(product_id)
                        ON DELETE CASCADE
                );
            """)

            # Only one primary image per product

            cur.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS
                    uq_one_primary_image_per_product
                ON product_images(product_id)
                WHERE is_primary = TRUE;
            """)

            # ==========================================
            # 6. PRODUCT_FEATURES
            # ==========================================

            cur.execute("""
                CREATE TABLE IF NOT EXISTS product_features (
                    feature_id BIGSERIAL PRIMARY KEY,

                    product_id BIGINT NOT NULL,
                    feature_text TEXT NOT NULL,
                    feature_order INTEGER,

                    FOREIGN KEY (product_id)
                        REFERENCES products(product_id)
                        ON DELETE CASCADE,

                    CONSTRAINT chk_feature_order
                        CHECK (
                            feature_order IS NULL
                            OR feature_order >= 0
                        ),

                    CONSTRAINT uq_product_feature_order
                        UNIQUE (product_id, feature_order)
                );
            """)

            # ==========================================
            # 7. PRODUCT_COLORS
            # ==========================================

            cur.execute("""
                CREATE TABLE IF NOT EXISTS product_colors (
                    color_id BIGSERIAL PRIMARY KEY,
                    product_id BIGINT NOT NULL,
                    color VARCHAR(100) NOT NULL,
                    color_role VARCHAR(20) NOT NULL,

                    FOREIGN KEY (product_id)
                        REFERENCES products(product_id)
                        ON DELETE CASCADE,

                    CONSTRAINT chk_product_color_role
                        CHECK (color_role IN ('Primary', 'Secondary')),

                    CONSTRAINT uq_product_color
                        UNIQUE (product_id, color, color_role)
                );
            """)

            # ==========================================
            # 8. PRODUCT_SIZES
            # ==========================================

            cur.execute("""
                CREATE TABLE IF NOT EXISTS product_sizes (
                    size_id BIGSERIAL PRIMARY KEY,
                    product_id BIGINT NOT NULL,
                    size VARCHAR(50) NOT NULL,

                    FOREIGN KEY (product_id)
                        REFERENCES products(product_id)
                        ON DELETE CASCADE,

                    CONSTRAINT uq_product_size
                        UNIQUE (product_id, size)
                );
            """)

            # ==========================================
            # 9. PRODUCT_ATTRIBUTES
            # Gender, Style, Material
            # ==========================================

            cur.execute("""
                CREATE TABLE IF NOT EXISTS product_attributes (
                    product_id BIGINT PRIMARY KEY,
                    gender VARCHAR(50),
                    style VARCHAR(100),
                    material TEXT,

                    FOREIGN KEY (product_id)
                        REFERENCES products(product_id)
                        ON DELETE CASCADE
                );
            """)

            # ==========================================
            # 10. PRODUCT_VIDEOS
            # ==========================================

            cur.execute("""
                CREATE TABLE IF NOT EXISTS product_videos (
                    video_id BIGSERIAL PRIMARY KEY,

                    product_id BIGINT NOT NULL,
                    video_title TEXT,
                    video_url TEXT NOT NULL,

                    FOREIGN KEY (product_id)
                        REFERENCES products(product_id)
                        ON DELETE CASCADE
                );
            """)

            # ==========================================
            # 8. PRODUCT_RELATIONS
            # ==========================================

            cur.execute("""
                CREATE TABLE IF NOT EXISTS product_relations (
                    relation_id BIGSERIAL PRIMARY KEY,

                    product_id BIGINT NOT NULL,
                    related_product_id BIGINT NOT NULL,

                    relation_type VARCHAR(100) NOT NULL,

                    FOREIGN KEY (product_id)
                        REFERENCES products(product_id)
                        ON DELETE CASCADE,

                    FOREIGN KEY (related_product_id)
                        REFERENCES products(product_id)
                        ON DELETE CASCADE,

                    CONSTRAINT chk_no_self_relation
                        CHECK (product_id <> related_product_id),

                    CONSTRAINT uq_product_relation
                        UNIQUE (
                            product_id,
                            related_product_id,
                            relation_type
                        )
                );
            """)

            # ==========================================
            # 9. INDEXES
            # ==========================================

            cur.execute("""
                CREATE INDEX IF NOT EXISTS
                    idx_products_domain
                ON products(domain_id);
            """)

            cur.execute("""
                CREATE INDEX IF NOT EXISTS
                    idx_products_price
                ON products(price);
            """)

            cur.execute("""
                CREATE INDEX IF NOT EXISTS
                    idx_products_title
                ON products(title);
            """)

            cur.execute("""
                CREATE INDEX IF NOT EXISTS
                    idx_categories_domain
                ON categories(domain_id);
            """)

            cur.execute("""
                CREATE INDEX IF NOT EXISTS
                    idx_categories_parent
                ON categories(parent_category_id);
            """)

            cur.execute("""
                CREATE INDEX IF NOT EXISTS
                    idx_product_categories_category
                ON product_categories(category_id);
            """)

            cur.execute("""
                CREATE INDEX IF NOT EXISTS
                    idx_product_images_product
                ON product_images(product_id);
            """)

            cur.execute("""
                CREATE INDEX IF NOT EXISTS
                    idx_product_features_product
                ON product_features(product_id);
            """)

            cur.execute("""
                CREATE INDEX IF NOT EXISTS
                    idx_product_colors_product
                ON product_colors(product_id);
            """)

            cur.execute("""
                CREATE INDEX IF NOT EXISTS
                    idx_product_sizes_product
                ON product_sizes(product_id);
            """)

            cur.execute("""
                CREATE INDEX IF NOT EXISTS
                    idx_product_attributes_gender
                ON product_attributes(gender);
            """)

            cur.execute("""
                CREATE INDEX IF NOT EXISTS
                    idx_product_videos_product
                ON product_videos(product_id);
            """)

            cur.execute("""
                CREATE INDEX IF NOT EXISTS
                    idx_product_relations_related
                ON product_relations(related_product_id);
            """)

            # ==========================================
            # 10. INSERT DEFAULT DOMAINS
            # ==========================================

            cur.execute("""
                INSERT INTO domains (domain_name)
                VALUES
                    ('Fashion'),
                    ('Electronics'),
                    ('Furniture')
                ON CONFLICT (domain_name) DO NOTHING;
            """)

        conn.commit()
        print("Database tables created successfully!")

    except Exception as e:
        conn.rollback()
        print(f"Error creating database tables: {e}")
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    create_tables()
