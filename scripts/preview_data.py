
import tkinter as tk
from tkinter import ttk, messagebox
import requests
from PIL import Image, ImageTk
from io import BytesIO
import json

from database.db_connection import get_connection


# Number of products to display
PRODUCTS_LIMIT = 20
SOURCE_NAME = "Amazon"


def load_products_from_database():
    """Load the first 20 Amazon products and their images from PostgreSQL."""

    conn = get_connection()

    try:
        cursor = conn.cursor()

        # Get first 10 products
        cursor.execute("""
            SELECT
                p.product_id,
                p.source_product_id,
                p.title,
                p.price,
                p.currency,
                p.average_rating,
                p.rating_count,
                p.description,
                p.brand,
                p.seller,
                d.domain_name
            FROM products p
            JOIN domains d
                ON p.domain_id = d.domain_id
            WHERE p.source = %s
            ORDER BY p.product_id ASC
            LIMIT %s;
        """, (SOURCE_NAME, PRODUCTS_LIMIT))

        product_rows = cursor.fetchall()

        products = []

        for row in product_rows:
            products.append({
                "product_id": row[0],
                "source_product_id": row[1],
                "title": row[2],
                "price": str(row[3]) if row[3] is not None else None,
                "currency": row[4],
                "average_rating": (
                    float(row[5]) if row[5] is not None else None
                ),
                "rating_count": row[6],
                "description": row[7],
                "brand": row[8],
                "seller": row[9],
                "domain": row[10],
                "images": []
            })

        # Get images for these products
        if products:
            product_ids = [p["product_id"] for p in products]

            cursor.execute("""
                SELECT
                    image_id,
                    product_id,
                    image_url,
                    is_primary
                FROM product_images
                WHERE product_id = ANY(%s)
                ORDER BY
                    product_id,
                    is_primary DESC,
                    image_id ASC;
            """, (product_ids,))

            image_rows = cursor.fetchall()

            # Map images to their products
            products_map = {
                p["product_id"]: p for p in products
            }

            for image in image_rows:
                image_id, product_id, image_url, is_primary = image

                products_map[product_id]["images"].append({
                    "image_id": image_id,
                    "image_url": image_url,
                    "is_primary": is_primary
                })

        cursor.close()

        return products

    finally:
        conn.close()


def display_value(value):
    if value is None:
        return ""

    return str(value)


def show_product_details(event=None):
    global current_images, current_image_index

    selected = tree.selection()

    if not selected:
        return

    index = int(selected[0])
    product = products[index]

    # Display product details
    details_text.delete("1.0", tk.END)

    product_details = {
        key: value
        for key, value in product.items()
        if key != "images"
    }

    product_details["images_count"] = len(product["images"])

    details_text.insert(
        tk.END,
        json.dumps(
            product_details,
            ensure_ascii=False,
            indent=2
        )
    )

    # Get product images
    current_images = product.get("images", [])
    current_image_index = 0

    display_image()


def display_image():
    global photo_reference

    if not current_images:
        image_label.configure(
            image="",
            text="No images available"
        )

        image_counter.configure(text="0 / 0")

        previous_button.configure(state="disabled")
        next_button.configure(state="disabled")

        photo_reference = None
        return

    image_data = current_images[current_image_index]

    image_url = image_data.get("image_url")

    if not image_url:
        image_label.configure(
            image="",
            text="Image URL unavailable"
        )
        return

    try:
        response = requests.get(image_url, timeout=15)
        response.raise_for_status()

        image = Image.open(BytesIO(response.content))
        image.thumbnail((300, 250))

        photo_reference = ImageTk.PhotoImage(image)

        image_label.configure(
            image=photo_reference,
            text=""
        )

        image_counter.configure(
            text=f"{current_image_index + 1} / {len(current_images)}"
        )

        previous_button.configure(
            state=(
                "normal"
                if current_image_index > 0
                else "disabled"
            )
        )

        next_button.configure(
            state=(
                "normal"
                if current_image_index < len(current_images) - 1
                else "disabled"
            )
        )

    except Exception as error:
        image_label.configure(
            image="",
            text=f"Could not load image:\n{error}"
        )

        image_counter.configure(
            text=f"{current_image_index + 1} / {len(current_images)}"
        )

        previous_button.configure(
            state=(
                "normal"
                if current_image_index > 0
                else "disabled"
            )
        )

        next_button.configure(
            state=(
                "normal"
                if current_image_index < len(current_images) - 1
                else "disabled"
            )
        )


def change_image(step):
    global current_image_index

    new_index = current_image_index + step

    if 0 <= new_index < len(current_images):
        current_image_index = new_index
        display_image()


# Load products from PostgreSQL
try:
    products = load_products_from_database()

    if not products:
        raise ValueError(
            "No Amazon products were found in the database."
        )

except Exception as error:
    root = tk.Tk()
    root.withdraw()

    messagebox.showerror(
        "Database Error",
        str(error)
    )

    root.destroy()
    raise SystemExit


# Current image variables
current_images = []
current_image_index = 0
photo_reference = None


# Create GUI
root = tk.Tk()

root.title("Savi - Amazon Fashion Products Preview")
root.geometry("1200x850")


title_label = ttk.Label(
    root,
    text="Amazon Fashion - First 10 Products",
    font=("Arial", 16, "bold")
)

title_label.pack(pady=10)


# Products table
table_frame = ttk.Frame(root)

table_frame.pack(
    fill="x",
    padx=10,
    pady=5
)

columns = (
    "product_id",
    "parent_asin",
    "title",
    "domain",
    "price",
    "rating"
)

tree = ttk.Treeview(
    table_frame,
    columns=columns,
    show="headings",
    height=10
)

tree.heading("product_id", text="Product ID")
tree.heading("parent_asin", text="Parent ASIN")
tree.heading("title", text="Title")
tree.heading("domain", text="Domain")
tree.heading("price", text="Price")
tree.heading("rating", text="Rating")

tree.column("product_id", width=90)
tree.column("parent_asin", width=120)
tree.column("title", width=400)
tree.column("domain", width=100)
tree.column("price", width=100)
tree.column("rating", width=80)


scrollbar = ttk.Scrollbar(
    table_frame,
    orient="vertical",
    command=tree.yview
)

tree.configure(
    yscrollcommand=scrollbar.set
)

tree.pack(
    side="left",
    fill="x",
    expand=True
)

scrollbar.pack(
    side="right",
    fill="y"
)


# Add products to table
for index, product in enumerate(products):

    tree.insert(
        "",
        "end",
        iid=str(index),
        values=(
            display_value(product["product_id"]),
            display_value(product["source_product_id"]),
            display_value(product["title"]),
            display_value(product["domain"]),
            display_value(product["price"]),
            display_value(product["average_rating"])
        )
    )


# Product images section
image_frame = ttk.LabelFrame(
    root,
    text="Product Images"
)

image_frame.pack(
    fill="x",
    padx=10,
    pady=5
)


image_label = ttk.Label(
    image_frame,
    text="Select a product"
)

image_label.pack(pady=5)


image_buttons = ttk.Frame(image_frame)
image_buttons.pack(pady=5)


previous_button = ttk.Button(
    image_buttons,
    text="Previous",
    command=lambda: change_image(-1),
    state="disabled"
)

previous_button.pack(
    side="left",
    padx=5
)


image_counter = ttk.Label(
    image_buttons,
    text="0 / 0"
)

image_counter.pack(
    side="left",
    padx=10
)


next_button = ttk.Button(
    image_buttons,
    text="Next",
    command=lambda: change_image(1),
    state="disabled"
)

next_button.pack(
    side="left",
    padx=5
)


# Product details section
details_label = ttk.Label(
    root,
    text="Full Product Details",
    font=("Arial", 12, "bold")
)

details_label.pack(pady=(10, 5))


details_frame = ttk.Frame(root)

details_frame.pack(
    fill="both",
    expand=True,
    padx=10,
    pady=5
)


details_text = tk.Text(
    details_frame,
    wrap="word",
    font=("Consolas", 10)
)


details_scrollbar = ttk.Scrollbar(
    details_frame,
    orient="vertical",
    command=details_text.yview
)

details_text.configure(
    yscrollcommand=details_scrollbar.set
)

details_text.pack(
    side="left",
    fill="both",
    expand=True
)

details_scrollbar.pack(
    side="right",
    fill="y"
)


# Product selection event
tree.bind(
    "<<TreeviewSelect>>",
    show_product_details
)


# Select first product automatically
if products:
    tree.selection_set("0")
    show_product_details()


root.mainloop()
