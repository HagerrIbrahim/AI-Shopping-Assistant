"""
Product catalog retriever and occasion shopping plan assembler.
Fetches relevant products for recommended categories from PostgreSQL
or a built-in fallback catalog across fashion, electronics, gifts, and home decor.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional

try:
    import psycopg
except ImportError:
    psycopg = None

from schemas import CategoryRecommendation, ShoppingRequest

logger = logging.getLogger(__name__)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "ai_shopping_assistant"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "Hager,808"),
    "connect_timeout": 2,
}

# Built-in curated catalog fallback spanning Fashion, Electronics, Gifts, and Home/Decoration
BUILTIN_CATALOG: Dict[str, List[Dict[str, Any]]] = {
    "Blazers": [
        {"product_id": 101, "title": "Tailored Slim Fit Navy Blazer", "price": 1450.0, "currency": "EGP", "brand": "Zara", "rating": 4.7},
        {"product_id": 102, "title": "Classic Black Formal Blazer", "price": 1800.0, "currency": "EGP", "brand": "Mango", "rating": 4.6},
        {"product_id": 103, "title": "Modern Linen Blend Summer Blazer", "price": 1250.0, "currency": "EGP", "brand": "Defacto", "rating": 4.4},
    ],
    "Formal Shoes": [
        {"product_id": 104, "title": "Classic Oxford Leather Dress Shoes", "price": 950.0, "currency": "EGP", "brand": "Aldo", "rating": 4.8},
        {"product_id": 105, "title": "Polished Derby Formal Shoes - Black", "price": 850.0, "currency": "EGP", "brand": "Clarks", "rating": 4.7},
    ],
    "Dresses": [
        {"product_id": 106, "title": "Elegant Evening Maxi Dress", "price": 1600.0, "currency": "EGP", "brand": "Zara", "rating": 4.9},
        {"product_id": 107, "title": "A-Line Cocktail Party Dress", "price": 1200.0, "currency": "EGP", "brand": "H&M", "rating": 4.5},
    ],
    "Shirts": [
        {"product_id": 108, "title": "Crisp White Cotton Dress Shirt", "price": 550.0, "currency": "EGP", "brand": "Town Team", "rating": 4.6},
        {"product_id": 109, "title": "Slim Fit Light Blue Business Shirt", "price": 620.0, "currency": "EGP", "brand": "Tie House", "rating": 4.5},
    ],
    "Trousers": [
        {"product_id": 110, "title": "Charcoal Grey Slim Formal Trousers", "price": 700.0, "currency": "EGP", "brand": "Zara", "rating": 4.6},
        {"product_id": 111, "title": "Classic Chino Trousers - Beige", "price": 580.0, "currency": "EGP", "brand": "Defacto", "rating": 4.4},
    ],
    "Ties": [
        {"product_id": 112, "title": "Silk Jacquard Formal Necktie", "price": 280.0, "currency": "EGP", "brand": "Tie House", "rating": 4.7},
        {"product_id": 113, "title": "Classic Navy Textured Slim Tie", "price": 220.0, "currency": "EGP", "brand": "Zara", "rating": 4.5},
    ],
    "Casual Shoes": [
        {"product_id": 114, "title": "Classic White Canvas Sneakers", "price": 650.0, "currency": "EGP", "brand": "Converse", "rating": 4.7},
        {"product_id": 115, "title": "Everyday Urban Walking Loafers", "price": 750.0, "currency": "EGP", "brand": "Aldo", "rating": 4.5},
    ],
    "Sports Shoes": [
        {"product_id": 116, "title": "Ultralight Breathable Running Shoes", "price": 1400.0, "currency": "EGP", "brand": "Adidas", "rating": 4.8},
        {"product_id": 117, "title": "Training & Gym Athletic Shoes", "price": 1200.0, "currency": "EGP", "brand": "Nike", "rating": 4.7},
    ],
    "Backpacks": [
        {"product_id": 118, "title": "Water-Resistant Campus Backpack with Laptop Sleeve", "price": 680.0, "currency": "EGP", "brand": "JanSport", "rating": 4.8},
        {"product_id": 119, "title": "Multi-Pocket University Travel Backpack", "price": 850.0, "currency": "EGP", "brand": "American Tourister", "rating": 4.7},
    ],
    "Laptop Bag": [
        {"product_id": 120, "title": "Slim Protective 15.6-inch Laptop Briefcase", "price": 550.0, "currency": "EGP", "brand": "Lenovo", "rating": 4.6},
    ],
    "Shorts": [
        {"product_id": 121, "title": "Quick-Dry Beach Swim Shorts", "price": 380.0, "currency": "EGP", "brand": "Defacto", "rating": 4.5},
        {"product_id": 122, "title": "Casual Cotton Chino Shorts", "price": 420.0, "currency": "EGP", "brand": "H&M", "rating": 4.4},
    ],
    "Tshirts": [
        {"product_id": 123, "title": "Basic Pure Cotton Crewneck T-Shirt", "price": 220.0, "currency": "EGP", "brand": "Cottonil", "rating": 4.8},
        {"product_id": 124, "title": "Printed Summer Graphic Tee", "price": 280.0, "currency": "EGP", "brand": "Zara", "rating": 4.5},
    ],
    "Flip Flops": [
        {"product_id": 125, "title": "Comfort Water-Resistant Beach Flip Flops", "price": 180.0, "currency": "EGP", "brand": "Havaianas", "rating": 4.6},
    ],
    "Sunglasses": [
        {"product_id": 126, "title": "Polarized UV400 Protection Sunglasses", "price": 450.0, "currency": "EGP", "brand": "Ray-Ban Style", "rating": 4.7},
    ],
    "Handbags": [
        {"product_id": 127, "title": "Classic Structured Leather Tote Handbag", "price": 950.0, "currency": "EGP", "brand": "Parfois", "rating": 4.7},
        {"product_id": 128, "title": "Minimalist Crossbody Shoulder Bag", "price": 650.0, "currency": "EGP", "brand": "Zara", "rating": 4.6},
    ],
    "Heels": [
        {"product_id": 129, "title": "Elegant Stiletto Pointed Toe Evening Pumps", "price": 890.0, "currency": "EGP", "brand": "Aldo", "rating": 4.7},
    ],
    "Clutches": [
        {"product_id": 130, "title": "Glitter Evening Party Clutch with Chain Strap", "price": 420.0, "currency": "EGP", "brand": "Parfois", "rating": 4.6},
    ],
    # Electronics
    "Headphones": [
        {"product_id": 201, "title": "Active Noise Cancelling Wireless Headphones", "price": 1250.0, "currency": "EGP", "brand": "Anker Soundcore", "rating": 4.8},
        {"product_id": 202, "title": "Foldable Over-Ear Study Headphones with Mic", "price": 650.0, "currency": "EGP", "brand": "JBL", "rating": 4.6},
    ],
    "Smartwatches": [
        {"product_id": 203, "title": "Fitness & Activity Tracker Smartwatch with AMOLED Display", "price": 1100.0, "currency": "EGP", "brand": "Xiaomi", "rating": 4.7},
        {"product_id": 204, "title": "Waterproof Health Tracking Smartwatch", "price": 1500.0, "currency": "EGP", "brand": "Huawei", "rating": 4.6},
    ],
    "Speakers": [
        {"product_id": 205, "title": "Portable Bluetooth Party Speaker with Bass Boost", "price": 850.0, "currency": "EGP", "brand": "JBL", "rating": 4.8},
        {"product_id": 206, "title": "Compact Wireless Waterproof Speaker", "price": 550.0, "currency": "EGP", "brand": "Anker", "rating": 4.6},
    ],
    "Power Banks": [
        {"product_id": 207, "title": "20,000mAh Fast Charging Dual-Port Power Bank", "price": 650.0, "currency": "EGP", "brand": "Anker", "rating": 4.9},
        {"product_id": 208, "title": "Ultra-Slim 10,000mAh Travel Power Bank", "price": 450.0, "currency": "EGP", "brand": "Joyroom", "rating": 4.6},
    ],
    "Chargers & Cables": [
        {"product_id": 209, "title": "65W GaN Fast Charger with Type-C Cable", "price": 380.0, "currency": "EGP", "brand": "Ugreen", "rating": 4.8},
    ],
    # Gifts & Fragrance
    "Perfumes & Fragrances": [
        {"product_id": 301, "title": "Luxury Floral Eau de Parfum - 100ml", "price": 1200.0, "currency": "EGP", "brand": "Lattafa", "rating": 4.8},
        {"product_id": 302, "title": "Fresh Citrus & Woody Fragrance for Men", "price": 950.0, "currency": "EGP", "brand": "Armaf", "rating": 4.7},
    ],
    "Gift Sets": [
        {"product_id": 303, "title": "Premium Fragrance & Body Lotion Gift Set", "price": 850.0, "currency": "EGP", "brand": "Bath & Body Works", "rating": 4.9},
        {"product_id": 304, "title": "Men's Grooming and Accessory Gift Box", "price": 650.0, "currency": "EGP", "brand": "Tie House", "rating": 4.7},
    ],
    "Photo Frames": [
        {"product_id": 305, "title": "Vintage Collage Wooden Photo Frame", "price": 260.0, "currency": "EGP", "brand": "Home Centre", "rating": 4.5},
    ],
    # Decoration & Home
    "Candles": [
        {"product_id": 401, "title": "Aromatic Lavender & Vanilla Scented Soy Candle", "price": 280.0, "currency": "EGP", "brand": "Bath & Body Works", "rating": 4.9},
        {"product_id": 402, "title": "Set of 3 Decorative Pillar Candles for Dinner Table", "price": 340.0, "currency": "EGP", "brand": "IKEA", "rating": 4.7},
        {"product_id": 403, "title": "Celebration Birthday Cake Candles Pack", "price": 90.0, "currency": "EGP", "brand": "Party Time", "rating": 4.6},
    ],
    "Lighting & Fairy Lights": [
        {"product_id": 404, "title": "10-Meter Warm White LED Fairy Lights (USB Powered)", "price": 180.0, "currency": "EGP", "brand": "Philips Style", "rating": 4.8},
        {"product_id": 405, "title": "Curtain String Lights for Parties and Bedroom Decor", "price": 320.0, "currency": "EGP", "brand": "Home Light", "rating": 4.7},
    ],
    "Wall Art": [
        {"product_id": 406, "title": "Modern Minimalist Canvas Wall Art Set (3 Pieces)", "price": 550.0, "currency": "EGP", "brand": "Gallery Decor", "rating": 4.7},
    ],
    "Cushions & Covers": [
        {"product_id": 407, "title": "Velvet Decorative Throw Pillow Covers (Pack of 2)", "price": 240.0, "currency": "EGP", "brand": "IKEA", "rating": 4.6},
    ],
    "Tableware & Dinnerware": [
        {"product_id": 408, "title": "Porcelain 16-Piece Modern Dinnerware Set", "price": 1400.0, "currency": "EGP", "brand": "Luminarc", "rating": 4.8},
        {"product_id": 409, "title": "Stainless Steel Premium Cutlery Set (24 Pieces)", "price": 680.0, "currency": "EGP", "brand": "Tramontina", "rating": 4.7},
    ],
    "Party Supplies": [
        {"product_id": 410, "title": "Deluxe Birthday Party Decoration Kit (Balloons, Banner, Confetti)", "price": 290.0, "currency": "EGP", "brand": "Party Time", "rating": 4.8},
        {"product_id": 411, "title": "Graduation Celebration Theme Banner and Balloons Kit", "price": 260.0, "currency": "EGP", "brand": "Celebrate", "rating": 4.7},
    ],
    # Supermarket & Food Ingredients
    "Rice & Grains": [
        {"product_id": 501, "title": "Egyptian Camolino White Rice - 1kg", "price": 38.0, "currency": "EGP", "brand": "Al-Doha", "rating": 4.9},
        {"product_id": 502, "title": "Premium Long Grain Basmati Rice - 1kg", "price": 85.0, "currency": "EGP", "brand": "Abu Kass", "rating": 4.8},
        {"product_id": 503, "title": "Brown Lentils for Koshary - 500g", "price": 28.0, "currency": "EGP", "brand": "Al-Doha", "rating": 4.7},
    ],
    "Pasta & Noodles": [
        {"product_id": 504, "title": "Italian Style Penne Rigate Pasta - 400g", "price": 22.0, "currency": "EGP", "brand": "Regina", "rating": 4.8},
        {"product_id": 505, "title": "Classic Spaghetti Pasta - 400g", "price": 22.0, "currency": "EGP", "brand": "Italiano", "rating": 4.7},
    ],
    "Meat & Poultry": [
        {"product_id": 506, "title": "Fresh Boneless Chicken Breast Fillet - 1kg", "price": 195.0, "currency": "EGP", "brand": "Fresh Poultry", "rating": 4.8},
        {"product_id": 507, "title": "Fresh Lean Minced Beef - 1kg", "price": 340.0, "currency": "EGP", "brand": "Local Butcher", "rating": 4.9},
    ],
    "Seafood": [
        {"product_id": 508, "title": "Fresh Sea Bass Fish Fillet - 500g", "price": 220.0, "currency": "EGP", "brand": "Seafood Market", "rating": 4.7},
    ],
    "Dairy & Eggs": [
        {"product_id": 509, "title": "Fresh Full Cream Cow Milk - 1 Liter", "price": 42.0, "currency": "EGP", "brand": "Juhayna", "rating": 4.9},
        {"product_id": 510, "title": "Farm Fresh Red Eggs - Carton of 15", "price": 75.0, "currency": "EGP", "brand": "Farm Fresh", "rating": 4.8},
        {"product_id": 511, "title": "Shredded Mozzarella Cheese - 300g", "price": 68.0, "currency": "EGP", "brand": "Domty", "rating": 4.6},
    ],
    "Bakery & Bread": [
        {"product_id": 512, "title": "Fresh Egyptian Baladi Bread Pack (5 Loaves)", "price": 15.0, "currency": "EGP", "brand": "Daily Bakery", "rating": 4.9},
        {"product_id": 513, "title": "Pita White Bread Pack (6 Loaves)", "price": 18.0, "currency": "EGP", "brand": "Rich Bake", "rating": 4.7},
    ],
    "Vegetables": [
        {"product_id": 514, "title": "Fresh Local Salad Tomatoes - 1kg", "price": 18.0, "currency": "EGP", "brand": "Farm Fresh", "rating": 4.7},
        {"product_id": 515, "title": "Fresh Yellow Cooking Onions - 1kg", "price": 24.0, "currency": "EGP", "brand": "Farm Fresh", "rating": 4.8},
        {"product_id": 516, "title": "Fresh Garlic Bulbs - 250g", "price": 20.0, "currency": "EGP", "brand": "Farm Fresh", "rating": 4.6},
    ],
    "Fruits": [
        {"product_id": 517, "title": "Fresh Sweet Bananas - 1kg", "price": 32.0, "currency": "EGP", "brand": "Fresh Market", "rating": 4.8},
    ],
    "Oils & Ghee": [
        {"product_id": 518, "title": "Pure Sunflower Cooking Oil - 800ml", "price": 65.0, "currency": "EGP", "brand": "Crystal", "rating": 4.9},
        {"product_id": 519, "title": "Extra Virgin Cold Pressed Olive Oil - 500ml", "price": 175.0, "currency": "EGP", "brand": "Wadi Food", "rating": 4.9},
    ],
    "Spices & Seasonings": [
        {"product_id": 520, "title": "Special Mixed Egyptian Spices & Cumin Blend - 100g", "price": 35.0, "currency": "EGP", "brand": "El-Attar", "rating": 4.8},
        {"product_id": 521, "title": "Pure Ground Black Pepper - 70g", "price": 32.0, "currency": "EGP", "brand": "Du Chef", "rating": 4.7},
    ],
    "Sauces & Condiments": [
        {"product_id": 522, "title": "Pure Concentrated Tomato Paste Sauce - 320g", "price": 24.0, "currency": "EGP", "brand": "Heinz", "rating": 4.8},
        {"product_id": 523, "title": "Garlic Dip & Tahini Sauce - 250g", "price": 28.0, "currency": "EGP", "brand": "Al-Bawadi", "rating": 4.7},
    ],
    "Canned Food": [
        {"product_id": 524, "title": "Cooked Ready Chickpeas for Koshary - 400g", "price": 26.0, "currency": "EGP", "brand": "Americana", "rating": 4.8},
    ],
    "Beverages": [
        {"product_id": 525, "title": "Natural Orange Juice - 1 Liter", "price": 35.0, "currency": "EGP", "brand": "Juhayna Pure", "rating": 4.8},
    ],
}


class CatalogRetriever:
    """Retrieves products matching shopping requests and builds occasion bundles."""

    def __init__(self, db_config: Optional[Dict[str, Any]] = None):
        self.db_config = db_config or DB_CONFIG
        self._db_available: Optional[bool] = None

    def check_db_availability(self) -> bool:
        """Check if PostgreSQL is reachable within timeout."""
        if self._db_available is not None:
            return self._db_available
        if psycopg is None:
            self._db_available = False
            return False
        try:
            with psycopg.connect(**self.db_config) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1;")
                    self._db_available = True
                    return True
        except Exception:
            self._db_available = False
            return False

    def retrieve_products_for_category(
        self,
        category: str,
        budget_max: Optional[float] = None,
        limit: int = 3,
    ) -> List[Dict[str, Any]]:
        """Fetch products for a category, filtered by budget."""
        # Try database first if available
        if self.check_db_availability():
            try:
                with psycopg.connect(**self.db_config) as conn:
                    with conn.cursor() as cur:
                        query = """
                            SELECT product_id, title, price, currency, brand, average_rating
                            FROM products
                            WHERE (domain ILIKE %s OR title ILIKE %s)
                        """
                        params: list[Any] = [f"%{category}%", f"%{category}%"]
                        if budget_max is not None:
                            query += " AND price <= %s"
                            params.append(budget_max)
                        query += " ORDER BY average_rating DESC NULLS LAST LIMIT %s;"
                        params.append(limit)

                        cur.execute(query, params)
                        rows = cur.fetchall()
                        if rows:
                            return [
                                {
                                    "product_id": r[0],
                                    "title": r[1],
                                    "price": float(r[2]) if r[2] else 0.0,
                                    "currency": r[3] or "EGP",
                                    "brand": r[4] or "Catalog Brand",
                                    "rating": float(r[5]) if r[5] else 4.5,
                                }
                                for r in rows
                            ]
            except Exception as exc:
                logger.warning(f"DB lookup failed for {category}: {exc}. Using fallback catalog.")

        # Fallback to curated catalog
        items = BUILTIN_CATALOG.get(category, [])
        if budget_max is not None:
            filtered = [item for item in items if item["price"] <= budget_max]
            if filtered:
                return filtered[:limit]
        if items:
            return items[:limit]

        # Generic synthesized fallback if catalog category has no pre-listed items
        return [
            {
                "product_id": 999,
                "title": f"Quality {category} - Curated Selection",
                "price": min(budget_max or 500.0, 500.0),
                "currency": "EGP",
                "brand": "Selected Choice",
                "rating": 4.5,
            }
        ]

    def build_occasion_shopping_plan(
        self,
        request: ShoppingRequest,
        per_category_limit: int = 2,
    ) -> Dict[str, Any]:
        """
        Assemble a complete occasion shopping plan containing recommended categories,
        reasoning texts, and budget-filtered product bundles.
        """
        if request.clarifying_question:
            return {
                "status": "clarification_needed",
                "clarifying_question": request.clarifying_question,
                "occasion": request.occasion,
                "category_plans": [],
                "estimated_total": 0.0,
            }

        total_budget = request.budget.max
        num_categories = max(1, len(request.categories))
        per_cat_budget = (total_budget / num_categories) if total_budget else None

        category_plans = []
        estimated_total = 0.0

        for cat_rec in request.categories:
            prods = self.retrieve_products_for_category(
                category=cat_rec.category,
                budget_max=per_cat_budget or total_budget,
                limit=per_category_limit,
            )
            cat_plan = {
                "category": cat_rec.category,
                "reason": cat_rec.reason,
                "keywords": cat_rec.keywords,
                "products": prods,
            }
            if prods:
                estimated_total += prods[0]["price"]
            category_plans.append(cat_plan)

        return {
            "status": "ready",
            "request_type": request.request_type,
            "occasion": request.occasion,
            "total_budget": total_budget,
            "currency": request.budget.currency,
            "already_owned_items": request.already_owned_items,
            "category_plans": category_plans,
            "estimated_total": round(estimated_total, 2),
            "within_budget": (estimated_total <= total_budget) if total_budget else True,
        }
