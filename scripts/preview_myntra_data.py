
from pathlib import Path
import html
import webbrowser

from database.db_connection import get_connection


LIMIT = 20
OUTPUT_FILE = Path("myntra_preview.html")


def get_products():
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    p.product_id,
                    p.source_product_id,
                    p.title,
                    p.brand,
                    p.price,
                    p.currency,

                    (
                        SELECT pi.image_url
                        FROM product_images pi
                        WHERE pi.product_id = p.product_id
                        ORDER BY pi.is_primary DESC, pi.image_id
                        LIMIT 1
                    ) AS image_url,

                    (
                        SELECT STRING_AGG(
                            c.category_name,
                            ' > ' ORDER BY c.category_id
                        )
                        FROM product_categories pc
                        JOIN categories c
                            ON c.category_id = pc.category_id
                        WHERE pc.product_id = p.product_id
                    ) AS category_path,

                    (
                        SELECT STRING_AGG(
                            pf.feature_text,
                            ' | ' ORDER BY pf.feature_order
                        )
                        FROM product_features pf
                        WHERE pf.product_id = p.product_id
                    ) AS features

                FROM products p
                WHERE p.source = 'Myntra'
                ORDER BY p.product_id DESC
                LIMIT %s;
            """, (LIMIT,))

            return cur.fetchall()

    finally:
        conn.close()


def safe(value):
    if value is None:
        return "Not available"
    return html.escape(str(value))


def create_html(products):
    cards = []

    for product in products:
        (
            product_id,
            source_product_id,
            title,
            brand,
            price,
            currency,
            image_url,
            category_path,
            features
        ) = product

        if image_url:
            image = f"""
                <img
                    src="{safe(image_url)}"
                    alt="{safe(title)}"
                    onerror="this.style.display='none';
                    this.nextElementSibling.style.display='flex';"
                >
                <div class="no-image">Image unavailable</div>
            """
        else:
            image = '<div class="no-image">No image available</div>'

        cards.append(f"""
            <article class="card">
                <div class="image-container">
                    {image}
                </div>

                <div class="details">
                    <h2>{safe(title)}</h2>

                    <p><b>Product ID:</b> {product_id}</p>
                    <p><b>Source ID:</b> {safe(source_product_id)}</p>
                    <p><b>Brand:</b> {safe(brand)}</p>
                    <p><b>Price:</b> {
                        safe(price) + " " + safe(currency)
                        if price is not None else "Not available"
                    }</p>

                    <p class="category">
                        <b>Category:</b><br>
                        {safe(category_path)}
                    </p>

                    <details>
                        <summary>View Features</summary>
                        <p>{safe(features)}</p>
                    </details>
                </div>
            </article>
        """)

    page = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">

        <title>Myntra Products Preview</title>

        <style>
            * {{
                box-sizing: border-box;
            }}

            body {{
                margin: 0;
                padding: 30px;
                font-family: Arial, sans-serif;
                background: #f4f5f9;
                color: #252525;
            }}

            header {{
                text-align: center;
                margin-bottom: 30px;
            }}

            header h1 {{
                color: #333;
            }}

            .grid {{
                display: grid;
                grid-template-columns:
                    repeat(auto-fill, minmax(250px, 1fr));
                gap: 22px;
            }}

            .card {{
                background: white;
                border-radius: 12px;
                overflow: hidden;
                box-shadow: 0 3px 12px #00000012;
            }}

            .image-container {{
                height: 280px;
                background: #eee;
                display: flex;
                align-items: center;
                justify-content: center;
            }}

            .image-container img {{
                width: 100%;
                height: 100%;
                object-fit: contain;
            }}

            .no-image {{
                display: none;
                align-items: center;
                justify-content: center;
                height: 100%;
                width: 100%;
                color: #888;
            }}

            .details {{
                padding: 16px;
                overflow-wrap: anywhere;
            }}

            .details h2 {{
                font-size: 17px;
                line-height: 1.4;
            }}

            .details p {{
                font-size: 13px;
                line-height: 1.6;
            }}

            .category {{
                color: #6741a5;
            }}

            details {{
                margin-top: 12px;
                padding: 10px;
                background: #f5f5f5;
                border-radius: 8px;
                font-size: 13px;
            }}

            summary {{
                cursor: pointer;
                font-weight: bold;
            }}
        </style>
    </head>

    <body>
        <header>
            <h1>Myntra Fashion Products</h1>
            <p>Showing {len(products)} latest products from PostgreSQL</p>
        </header>

        <main class="grid">
            {''.join(cards)}
        </main>
    </body>
    </html>
    """

    OUTPUT_FILE.write_text(page, encoding="utf-8")
    print(f"Preview created: {OUTPUT_FILE.resolve()}")
    print(f"Products displayed: {len(products)}")

    webbrowser.open(OUTPUT_FILE.resolve().as_uri())


def main():
    print("Reading Myntra products from PostgreSQL...")

    products = get_products()

    if not products:
        print("No Myntra products found.")
        return

    create_html(products)


if __name__ == "__main__":
    main()
