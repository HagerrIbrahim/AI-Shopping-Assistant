import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from schemas import ShoppingRequest, CategoryRecommendation, Budget, ProductFilters
from chatbot_service import postprocess_model_output, ALLOWED_CATEGORIES, _is_category_owned
from catalog_retriever import CatalogRetriever


class OccasionPlanningUnitTests(unittest.TestCase):
    def setUp(self):
        self.retriever = CatalogRetriever()

    def test_new_categories_in_allowed_list(self):
        for cat in [
            "Candles", "Headphones", "Smartwatches", "Speakers", "Power Banks",
            "Lighting & Fairy Lights", "Tableware & Dinnerware", "Party Supplies"
        ]:
            self.assertIn(cat, ALLOWED_CATEGORIES)

    def test_category_recommendation_schema_with_reason(self):
        rec = CategoryRecommendation(
            category="Blazers",
            reason="Blazers provide a sharp, polished formal appearance essential for a graduation dinner.",
            keywords=["navy blazer", "formal blazer"]
        )
        self.assertEqual(rec.category, "Blazers")
        self.assertTrue(len(rec.reason) > 10)
        self.assertIn("navy blazer", rec.keywords)

    def test_occasion_based_shopping_request_schema(self):
        req = ShoppingRequest(
            request_type="occasion_based",
            occasion="graduation dinner",
            categories=[
                CategoryRecommendation(
                    category="Blazers",
                    reason="Polished look for celebration dinner.",
                    keywords=["blazer"]
                ),
                CategoryRecommendation(
                    category="Formal Shoes",
                    reason="Classic leather shoes complete the formal dress code.",
                    keywords=["oxford shoes"]
                ),
                CategoryRecommendation(
                    category="Candles",
                    reason="Candles create a celebratory and warm ambiance for the dinner table.",
                    keywords=["scented candles"]
                ),
            ],
            already_owned_items=["plates"],
            budget=Budget(max=2500, currency="EGP"),
            language="en"
        )
        self.assertEqual(req.request_type, "occasion_based")
        self.assertEqual(req.occasion, "graduation dinner")
        self.assertEqual(len(req.categories), 3)
        self.assertEqual(req.already_owned_items, ["plates"])
        self.assertEqual(req.budget.max, 2500)

    def test_exclude_already_owned_items(self):
        # Customer already has plates, formal shoes, and candles
        self.assertTrue(_is_category_owned("Tableware & Dinnerware", ["plates"]))
        self.assertTrue(_is_category_owned("Formal Shoes", ["shoes"]))
        self.assertTrue(_is_category_owned("Casual Shoes", ["shoes"]))
        self.assertTrue(_is_category_owned("Candles", ["candles"]))
        self.assertTrue(_is_category_owned("Blazers", ["blazer"]))
        self.assertTrue(_is_category_owned("Sunglasses", ["نضارة شمس"]))

        # Unowned items
        self.assertFalse(_is_category_owned("Blazers", ["plates", "shoes"]))
        self.assertFalse(_is_category_owned("Candles", ["plates", "shoes"]))

    def test_postprocess_filters_owned_categories_and_injects_reason(self):
        raw_output = {
            "request_type": "occasion_based",
            "occasion": "graduation dinner",
            "categories": [
                {"category": "Blazers", "reason": "Sharp formal look for graduation"},
                {"category": "Tableware & Dinnerware", "reason": "Plates for dining"},
                {"category": "Formal Shoes", "reason": "Formal footwear"},
                {"category": "Candles", "reason": ""},  # empty reason should be auto-filled
            ],
            "already_owned_items": ["plates", "shoes"],
            "budget": {"max": 2000, "currency": "EGP"},
            "language": "en"
        }
        processed = postprocess_model_output(
            "I'm preparing for a graduation dinner with 2000 budget. I already have plates and shoes.",
            raw_output
        )
        cat_names = [c["category"] for c in processed["categories"]]
        # Tableware & Dinnerware (plates) and Formal Shoes (shoes) must be excluded!
        self.assertNotIn("Tableware & Dinnerware", cat_names)
        self.assertNotIn("Formal Shoes", cat_names)
        self.assertIn("Blazers", cat_names)
        self.assertIn("Candles", cat_names)

        # Check reason is non-empty for all remaining
        for c in processed["categories"]:
            self.assertTrue(len(c["reason"]) > 5)

    def test_postprocess_mixed_language_detection(self):
        msg = "عايز اجهز للـ gym ومعايا 2000 EGP"
        raw_output = {
            "request_type": "occasion_based",
            "occasion": "sports / training",
            "categories": [
                {"category": "Sports Shoes", "reason": "Athletic footwear for running"}
            ],
            "language": "mixed"
        }
        processed = postprocess_model_output(msg, raw_output)
        self.assertEqual(processed["language"], "mixed")

    def test_catalog_retriever_builds_occasion_plan(self):
        req = ShoppingRequest(
            request_type="occasion_based",
            occasion="birthday party",
            categories=[
                CategoryRecommendation(
                    category="Party Supplies",
                    reason="Colorful decorations and balloons set the festive theme.",
                    keywords=["balloons", "banners"]
                ),
                CategoryRecommendation(
                    category="Candles",
                    reason="Candles are essential for the birthday cake celebration.",
                    keywords=["birthday candles"]
                ),
                CategoryRecommendation(
                    category="Speakers",
                    reason="Bluetooth speaker brings high-energy music to the celebration.",
                    keywords=["party speaker"]
                ),
            ],
            budget=Budget(max=1500, currency="EGP"),
            language="en"
        )
        plan = self.retriever.build_occasion_shopping_plan(req)
        self.assertEqual(plan["status"], "ready")
        self.assertEqual(len(plan["category_plans"]), 3)
        for cat_plan in plan["category_plans"]:
            self.assertIn(cat_plan["category"], ["Party Supplies", "Candles", "Speakers"])
            self.assertTrue(len(cat_plan["reason"]) > 10)
            self.assertTrue(len(cat_plan["products"]) > 0)
        self.assertLessEqual(plan["estimated_total"], 2000)

    def test_clarifying_question_for_ambiguous_request(self):
        req = ShoppingRequest(
            request_type="occasion_based",
            clarifying_question="What occasion or event are you shopping for, and do you have a preferred budget?",
            categories=[],
            budget=Budget(),
            language="en"
        )
        plan = self.retriever.build_occasion_shopping_plan(req)
        self.assertEqual(plan["status"], "clarification_needed")
        self.assertIn("clarifying_question", plan)

    def test_agent_name_is_savi(self):
        from chatbot_service import SYSTEM_PROMPT
        self.assertIn("You are Savi", SYSTEM_PROMPT)

    def test_food_and_grocery_categories_exist(self):
        for cat in [
            "Vegetables", "Fruits", "Meat & Poultry", "Dairy & Eggs",
            "Rice & Grains", "Pasta & Noodles", "Oils & Ghee",
            "Spices & Seasonings", "Sauces & Condiments"
        ]:
            self.assertIn(cat, ALLOWED_CATEGORIES)

    def test_meal_based_shopping_bundle(self):
        # A meal shopping request for Pasta Bolognese
        req = ShoppingRequest(
            request_type="occasion_based",
            occasion="pasta bolognese dinner",
            categories=[
                CategoryRecommendation(
                    category="Pasta & Noodles",
                    reason="Penne pasta forms the foundation of the Bolognese meal.",
                    keywords=["penne pasta"]
                ),
                CategoryRecommendation(
                    category="Meat & Poultry",
                    reason="Minced beef is the core protein ingredient for the sauce.",
                    keywords=["minced beef"]
                ),
                CategoryRecommendation(
                    category="Sauces & Condiments",
                    reason="Tomato paste creates the rich savory base.",
                    keywords=["tomato paste"]
                ),
                CategoryRecommendation(
                    category="Vegetables",
                    reason="Onions and garlic provide aromatic base flavors.",
                    keywords=["onions", "garlic"]
                ),
            ],
            budget=Budget(max=500, currency="EGP"),
            language="en"
        )
        plan = self.retriever.build_occasion_shopping_plan(req)
        self.assertEqual(plan["status"], "ready")
        self.assertEqual(len(plan["category_plans"]), 4)
        for cat_plan in plan["category_plans"]:
            self.assertTrue(len(cat_plan["products"]) > 0)
        self.assertLessEqual(plan["estimated_total"], 500)

    def test_meal_ingredient_already_owned_exclusion(self):
        # Customer making pizza: already has flour and mozzarella
        self.assertTrue(_is_category_owned("Bakery & Bread", ["flour"]))
        self.assertTrue(_is_category_owned("Dairy & Eggs", ["cheese"]))
        self.assertTrue(_is_category_owned("Rice & Grains", ["rice"]))
        self.assertTrue(_is_category_owned("Oils & Ghee", ["زيت"]))

        raw_output = {
            "request_type": "occasion_based",
            "occasion": "pizza dinner",
            "categories": [
                {"category": "Bakery & Bread", "reason": "Flour for dough"},
                {"category": "Dairy & Eggs", "reason": "Mozzarella cheese"},
                {"category": "Sauces & Condiments", "reason": "Tomato pizza sauce"},
                {"category": "Vegetables", "reason": "Peppers and olives"},
            ],
            "already_owned_items": ["flour", "cheese"],
            "budget": {"max": 300, "currency": "EGP"},
            "language": "en"
        }
        processed = postprocess_model_output(
            "I want to make pizza at home, budget 300 EGP. I already have flour and cheese.",
            raw_output
        )
        cats = [c["category"] for c in processed["categories"]]
        self.assertNotIn("Bakery & Bread", cats)
        self.assertNotIn("Dairy & Eggs", cats)
        self.assertIn("Sauces & Condiments", cats)
        self.assertIn("Vegetables", cats)

    def test_language_consistency_arabic_reasoning_preserved(self):
        arabic_reason = "الأرز الأبيض والعدس البني المكونان الأساسيان لطبق الكشري المصري."
        raw_output = {
            "request_type": "occasion_based",
            "occasion": "كشري مصري",
            "categories": [
                {"category": "Rice & Grains", "reason": arabic_reason, "keywords": ["رز", "عدس"]}
            ],
            "language": "ar"
        }
        processed = postprocess_model_output("عايز اعمل كشري مصري في البيت", raw_output)
        self.assertEqual(processed["language"], "ar")
        self.assertEqual(processed["categories"][0]["reason"], arabic_reason)


if __name__ == "__main__":
    unittest.main()
