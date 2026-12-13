import json
import re
from copy import deepcopy

from pydantic import ValidationError

from app.integrations.model_adapters import (
    BaseModelAdapter,
    LLMResponseError,
    ModelJSONError,
)
from app.integrations.retrieval_client import (
    BaseRetrievalClient,
    DisabledRetrievalClient,
)
from app.schemas.shopping import (
    CategoryPlan,
    ChatRequest,
    ChatResponse,
    ResponseMeta,
    RetrievedProduct,
    ShoppingRequest,
)

# Allowed values taken from the product catalog and domain categories:
ALLOWED_CATEGORIES = [
    # Fashion & Apparel
    "Tshirts", "Shirts", "Tops", "Tunics", "Kurtas", "Kurtis", "Kurta Sets",
    "Sweatshirts", "Sweaters", "Jackets", "Blazers", "Dresses", "Skirts",
    "Jeans", "Trousers", "Shorts", "Track Pants", "Leggings", "Capris",
    "Lounge Pants", "Night suits", "Nightdress", "Sarees", "Dupatta",
    "Bra", "Briefs", "Boxers", "Trunk", "Innerwear Vests", "Socks",
    "Casual Shoes", "Sports Shoes", "Formal Shoes", "Heels", "Flats",
    "Sandals", "Sports Sandals", "Flip Flops",
    # Accessories & Jewellery
    "Watches", "Sunglasses", "Belts", "Wallets", "Ties", "Cufflinks",
    "Scarves", "Stoles", "Caps", "Handbags", "Clutches", "Backpacks",
    "Duffel Bag", "Laptop Bag", "Earrings", "Necklace and Chains", "Pendant",
    "Ring", "Bangle", "Bracelet", "Jewellery Set", "Accessory Gift Set",
    # Electronics
    "Headphones", "Smartwatches", "Speakers", "Power Banks", "Chargers & Cables",
    # Gifts & Fragrance
    "Perfumes & Fragrances", "Gift Sets", "Photo Frames",
    # Decoration & Home
    "Candles", "Lighting & Fairy Lights", "Wall Art", "Cushions & Covers",
    "Tableware & Dinnerware", "Party Supplies",
    # Supermarket & Food Ingredients
    "Vegetables", "Fruits", "Meat & Poultry", "Seafood", "Dairy & Eggs",
    "Bakery & Bread", "Rice & Grains", "Pasta & Noodles", "Oils & Ghee",
    "Spices & Seasonings", "Sauces & Condiments", "Canned Food", "Beverages",
]

ALLOWED_COLORS = [
    "Beige", "Black", "Blue", "Bronze", "Brown", "Burgundy", "Charcoal",
    "Coffee Brown", "Copper", "Cream", "Fluorescent Green", "Gold", "Green",
    "Grey", "Grey Melange", "Khaki", "Lavender", "Lime Green", "Magenta",
    "Maroon", "Mauve", "Metallic", "Multi", "Mushroom Brown", "Mustard",
    "Navy Blue", "Nude", "Off White", "Olive", "Orange", "Peach", "Pink",
    "Purple", "Red", "Rose", "Rust", "Sea Green", "Silver", "Skin", "Steel",
    "Tan", "Taupe", "Teal", "Turquoise Blue", "White", "Yellow",
]

SYSTEM_PROMPT = (
    """
You are Savi, the request-understanding and shopping-planner component of an AI Shopping Assistant.

Convert the customer's message into a JSON object matching the ShoppingRequest schema.

JSON top-level fields:
- request_type: "specific_product" or "occasion_based"
- category: string or null (used for specific_product requests; must be null for occasion_based)
- search_query: string or null (used for specific_product requests; must be null for occasion_based)
- occasion: string or null (the stated or inferred occasion, event, trip, or meal/goal, e.g. "graduation dinner", "beach vacation", "pasta bolognese", "koshary dinner")
- categories: array of objects (used for occasion_based requests)
  Each object MUST contain:
  - category: string (EXACT match from the allowed catalog categories list below)
  - reason: string (a concise, practical reasoning text explaining WHY this category is relevant to the occasion/goal)
  - keywords: array of concise search keywords for this category
- already_owned_items: array of strings (items the customer explicitly mentions already owning or having, e.g. ["plates", "shoes", "rice", "blazer", "oil"])
- clarifying_question: string or null (ask one concise clarifying question ONLY if the request is too vague/ambiguous to infer any meaningful categories or occasion; otherwise null)
- filters: object with color, brand, size, gender, occasion
- budget: object with min, max, currency
- language: "en", "ar", or "mixed"

Rules:
1. Detect request_type:
   - "specific_product": Customer asks for a single specific product or ingredient (e.g. "I need a navy blazer", "عايز كوتشي رياضي", "black handbag under 1500", "كيلو رز بسمتي", "scented candles").
     Set request_type="specific_product", category to the matching allowed category, search_query to search keywords, categories to [], and occasion to null.
   - "occasion_based": Customer mentions an occasion, event, trip, general goal, or a meal to prepare (e.g. "I'm preparing for a graduation dinner", "going on vacation", "عايزة أجهز لفرح صاحبتي", "prepare for university", "I want to cook Koshary", "عايز اعمل مكرونة بشاميل").
     Set request_type="occasion_based", category=null, search_query=null, and populate "categories" with ALL genuinely relevant categories from the allowed list across fashion, electronics, gifts, home decor, and food ingredients.
2. Occasion & Meal-Based Recommendations:
   - For occasion_based requests, identify ALL categories genuinely helpful for that event or meal.
   - Meal-based requests: When a user requests a meal or dish, treat it as ordinary occasion-based shopping—identify its essential ingredients across the grocery categories (e.g., Rice & Grains, Pasta & Noodles, Meat & Poultry, Vegetables, Sauces & Condiments, Spices & Seasonings).
   - For EVERY category in "categories", provide a practical "reason" explaining how it serves the customer's goal.
   - Extract already_owned_items (e.g. "I already have plates and rice" -> ["plates", "rice"]). CRITICAL: NEVER include a category in "categories" if the customer already owns items of that category.
3. Language Consistency (CRITICAL):
   - The reasoning in "reason", any "clarifying_question", and any descriptive text MUST use the EXACT same language as the customer's message:
     - If the user writes in Arabic / Egyptian Arabic (e.g. "عايزة أجهز لفرح" / "عايز اعمل كشري"), write the "reason" in natural Arabic/Egyptian Arabic, and any "clarifying_question" in Arabic.
     - If the user writes in English, write the "reason" and "clarifying_question" in English.
     - If the user writes in mixed Arabic/English, write the "reason" and "clarifying_question" in mixed/bilingual phrasing.
   - Catalog category names in "category" MUST ALWAYS remain the exact standardized English names from the allowed catalog list below for system lookup.
4. Ambiguity Handling:
   - If the request is so broad that no occasion, meal, or categories can be deduced (e.g. "can you help me shop?", "عايز اشتري حاجة ومش عارف"), provide one polite clarifying_question in the customer's language and leave categories empty.
5. Gender and Filters:
   - Infer gender from context when mentioned ("mom", "مراتي", "حريمي", "sister" -> "Women"; "dad", "ابني", "رجالي", "brother" -> "Men").
6. Budget:
   - "under 2000" / "أقل من 2000" / "max 2000" -> min=null, max=2000.
   - "between 500 and 1500" -> min=500, max=1500.
   - Default currency is "EGP".
7. Return ONLY a valid JSON object matching this schema. No markdown wrapping outside the JSON.

Allowed catalog categories (copy exactly, including capital letters and spaces):
"""
    + ", ".join(ALLOWED_CATEGORIES)
    + """

Allowed colors (copy exactly):
"""
    + ", ".join(ALLOWED_COLORS)
    + """

Mapping examples:
- "sneakers" / "كوتشي" -> "Sports Shoes"
- "dress" / "فستان" / "دريس" -> "Dresses"
- "blazer" / "بليزر" / "بدلة" -> "Blazers"
- "headphone" / "سماعات رأس" / "سماعة" -> "Headphones"
- "candle" / "شموع" / "شمع" -> "Candles"
- "plates" / "dishes" / "أطباق" / "صحون" -> "Tableware & Dinnerware"
- "speaker" / "صب" / "مكبر صوت" -> "Speakers"
- "fairy lights" / "إضاءة" / "حبل نور" -> "Lighting & Fairy Lights"
- "party decor" / "زينة" / "بلالين" -> "Party Supplies"
- "navy" / "كحلي" -> "Navy Blue"
- "white" / "أبيض" -> "White"
- "black" / "أسود" -> "Black"
Never output a category or color that is not in the lists above.
"""
)

# Occasion pattern fallback for explicit mentions
OCCASION_MAPPINGS = [
    (re.compile(r"\b(job\s+interview|interview|انترفيو|مقابل[ةه]\s*عمل)\b", re.IGNORECASE), "job interview"),
    (re.compile(r"\b(graduation(?:\s+party)?|تخرج)\b", re.IGNORECASE), "graduation party"),
    (re.compile(r"\b(wedding|فرح|زفاف|عرس)\b", re.IGNORECASE), "wedding"),
    (re.compile(r"\b(engagement|خطوب[ةه])\b", re.IGNORECASE), "engagement"),
    (re.compile(r"\b(university|college|جامع[ةه]|كلي[ةه])\b", re.IGNORECASE), "university"),
    (re.compile(r"\b(work|office|شغل|عمل|مكتب)\b", re.IGNORECASE), "work"),
    (re.compile(r"\b(party|حفل[ةه]|سهر[ةه])\b", re.IGNORECASE), "party"),
    (re.compile(r"\b(travel|سفر|رحل[ةه])\b", re.IGNORECASE), "travel"),
    (re.compile(r"\b(everyday(?:\s+use)?|يومي|خروج(?:ات)?\s*يومي[ةه]?)\b", re.IGNORECASE), "everyday"),
    (re.compile(r"\b(beach|بحر|مصيف|شاطئ)\b", re.IGNORECASE), "beach"),
    (re.compile(r"\b(gym|sports?|تمرين|جيم|رياض[ةه])\b", re.IGNORECASE), "sports / training"),
    (re.compile(r"\b(gift|birthday|هدي[ةه]|عيد\s*ميلاد)\b", re.IGNORECASE), "gift"),
    (re.compile(r"\b(eid|عيد)\b", re.IGNORECASE), "eid"),
    (re.compile(r"\b(school|مدرس[ةه])\b", re.IGNORECASE), "school"),
]

CATEGORY_SYNONYMS = {
    "Tableware & Dinnerware": ["plate", "plates", "dish", "dishes", "cutlery", "spoon", "fork", "طبقة", "اطباق", "أطباق", "صحون", "مواعين"],
    "Formal Shoes": ["shoe", "shoes", "formal shoe", "جزمة", "حذاء", "شوز"],
    "Casual Shoes": ["shoe", "shoes", "sneaker", "sneakers", "كوتشي", "شوز", "حذاء"],
    "Sports Shoes": ["shoe", "shoes", "sneaker", "sneakers", "running shoe", "كوتشي", "حذاء رياضي"],
    "Heels": ["heel", "heels", "high heel", "كعب"],
    "Flats": ["flat", "flats", "باليرينا"],
    "Sandals": ["sandal", "sandals", "صندل"],
    "Flip Flops": ["flip flop", "flip flops", "slipper", "slippers", "شبشب", "سليبر"],
    "Blazers": ["blazer", "blazers", "suit", "بدلة", "بليزر"],
    "Shirts": ["shirt", "shirts", "قميص", "قمصان"],
    "Tshirts": ["tshirt", "t-shirt", "تيشيرت", "تي شيرت"],
    "Dresses": ["dress", "dresses", "فستان", "فساتين", "دريس"],
    "Ties": ["tie", "ties", "كرافتة", "كرافات", "ربطة عنق"],
    "Watches": ["watch", "watches", "ساعة", "ساعات"],
    "Smartwatches": ["smartwatch", "smart watch", "ساعة سمارت", "ساعة ذكية"],
    "Headphones": ["headphone", "headphones", "earphone", "earphones", "سماعة", "سماعات"],
    "Speakers": ["speaker", "speakers", "صب", "مكبر صوت"],
    "Candles": ["candle", "candles", "شمع", "شموع"],
    "Sunglasses": ["sunglasses", "sun glasses", "نظارة شمس", "نضارة شمس", "نظارة", "نضارة"],
    "Backpacks": ["backpack", "backpacks", "شنطة ظهر", "باك باك"],
    "Handbags": ["handbag", "handbags", "purse", "شنطة يد", "شنطة حريمي"],
    "Laptop Bag": ["laptop bag", "شنطة لابتوب"],
    "Power Banks": ["power bank", "powerbank", "باور بانك"],
    "Lighting & Fairy Lights": ["fairy lights", "lights", "lighting", "حبل نور", "إضاءة", "اضاءة"],
    "Party Supplies": ["party supplies", "balloons", "decorations", "زينة", "بلالين"],
    # Grocery & Food Ingredients
    "Rice & Grains": ["rice", "grain", "grains", "lentils", "ارز", "رز", "حبوب", "عدس"],
    "Pasta & Noodles": ["pasta", "noodles", "spaghetti", "مكرونة", "نودلز", "اسباجتي"],
    "Oils & Ghee": ["oil", "ghee", "butter", "زيت", "سمنة", "زبدة"],
    "Dairy & Eggs": ["milk", "cheese", "eggs", "egg", "yogurt", "لبن", "حليب", "جبنة", "بيض", "زبادي"],
    "Meat & Poultry": ["meat", "chicken", "beef", "poultry", "لحمة", "لحم", "فراخ", "دجاج"],
    "Bakery & Bread": ["bread", "flour", "عيش", "خبز", "دقيق"],
    "Sauces & Condiments": ["sauce", "tomato paste", "صلصة", "صوص"],
    "Spices & Seasonings": ["spices", "seasoning", "salt", "pepper", "بهارات", "توابل", "ملح", "فلفل"],
    "Vegetables": ["vegetables", "onion", "onions", "tomato", "tomatoes", "garlic", "خضار", "بصل", "طماطم", "توم", "ثوم"],
}


def _match_allowed(value: str, allowed: list[str]) -> str:
    """Return the allowed value that equals `value` ignoring case/spacing."""
    wanted = " ".join(value.lower().split())
    for item in allowed:
        if item.lower() == wanted:
            return item
    return value


def _extract_explicit_occasion(message: str) -> str | None:
    for pattern, occasion in OCCASION_MAPPINGS:
        if pattern.search(message):
            return occasion
    return None


def _detect_language(message: str, model_lang: str | None = None) -> str:
    if model_lang in ("en", "ar", "mixed"):
        return model_lang
    has_arabic = bool(re.search(r"[\u0600-\u06FF]", message))
    has_english = bool(re.search(r"[a-zA-Z]", message))
    if has_arabic and has_english:
        return "mixed"
    if has_arabic:
        return "ar"
    return "en"


def _is_category_owned(category: str, owned_items: list[str]) -> bool:
    """Return True if any item in owned_items corresponds to this category."""
    if not owned_items:
        return False
    cat_lower = category.lower()
    for owned in owned_items:
        if not owned or not isinstance(owned, str):
            continue
        o_lower = owned.strip().lower()
        if not o_lower:
            continue
        if o_lower in cat_lower or cat_lower in o_lower:
            return True
        o_words = [
            w[:-1] if w.endswith("s") and len(w) > 3 else w
            for w in o_lower.split()
        ]
        cat_words = [
            w[:-1] if w.endswith("s") and len(w) > 3 else w
            for w in cat_lower.split()
        ]
        if any(w in cat_words for w in o_words):
            return True
        synonyms = CATEGORY_SYNONYMS.get(category, [])
        for syn in synonyms:
            if syn.lower() in o_lower or o_lower in syn.lower():
                return True
    return False


def decode_model_output(model_output: str) -> object:
    """Strip Qwen <think> blocks / markdown code fences and parse JSON."""
    text = model_output.strip()

    # Remove Qwen3 thinking traces if present
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE).strip()

    # Remove markdown fenced code block wrappers if present
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*\n?", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\n?```\s*$", "", text).strip()

    try:
        return json.loads(text)
    except (ValueError, TypeError):
        # Fallback: extract outermost JSON object if surrounded by extra text
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except (ValueError, TypeError):
                pass
        raise ModelJSONError("Model returned invalid JSON.")


def postprocess_model_output(message: str, parsed_output: object) -> object:
    """Apply deterministic category, color, occasion, already-owned exclusion, and language normalization."""
    parsed_output = deepcopy(parsed_output)
    if not isinstance(parsed_output, dict):
        return parsed_output

    search_query = parsed_output.get("search_query")
    if search_query is not None and not isinstance(search_query, str):
        parsed_output["search_query"] = str(search_query)

    # Detect request_type if missing
    req_type = parsed_output.get("request_type")
    cats = parsed_output.get("categories")
    if not req_type:
        if isinstance(cats, list) and len(cats) > 0:
            req_type = "occasion_based"
        else:
            req_type = "specific_product"
    parsed_output["request_type"] = req_type

    # Extract / sanitize already_owned_items
    owned = parsed_output.get("already_owned_items")
    if not isinstance(owned, list):
        owned = []
    owned_patterns = [
        r"(?:already have|already got|already own|i have)\s+([a-zA-Z\s,]+?)(?:\.|$|,|\band\b)",
        r"(?:معايا|عندي|اشتريت خلاص)\s+([\u0600-\u06FF\s]+?)(?:\.|$|,|\bو\b)",
    ]
    for pat in owned_patterns:
        for match in re.finditer(pat, message, re.IGNORECASE):
            extracted = match.group(1).strip()
            if extracted and extracted not in owned:
                owned.append(extracted)
    parsed_output["already_owned_items"] = owned

    # Process filters & occasion fallback
    filters = parsed_output.get("filters")
    if not isinstance(filters, dict):
        filters = {}
        parsed_output["filters"] = filters

    occasion = parsed_output.get("occasion") or filters.get("occasion")
    if not occasion:
        explicit_occasion = _extract_explicit_occasion(message)
        if explicit_occasion is not None:
            occasion = explicit_occasion
            filters["occasion"] = explicit_occasion
    parsed_output["occasion"] = occasion

    if req_type == "occasion_based":
        parsed_output["category"] = None
        parsed_output["search_query"] = None
        raw_cats = parsed_output.get("categories")
        cleaned_cats = []
        if isinstance(raw_cats, list):
            seen_categories: set[str] = set()
            for rec in raw_cats:
                if not isinstance(rec, dict):
                    continue
                cat_name = rec.get("category", "")
                if not isinstance(cat_name, str) or not cat_name.strip():
                    continue
                matched_cat = _match_allowed(cat_name, ALLOWED_CATEGORIES)
                if matched_cat not in ALLOWED_CATEGORIES:
                    continue
                if _is_category_owned(matched_cat, owned):
                    continue
                if matched_cat in seen_categories:
                    continue
                seen_categories.add(matched_cat)

                reason = rec.get("reason")
                if not isinstance(reason, str) or len(reason.strip()) < 5:
                    reason = (
                        f"{matched_cat} is well-suited for "
                        f"{occasion or 'this occasion'}."
                    )
                else:
                    reason = reason.strip()

                keywords = rec.get("keywords")
                if not isinstance(keywords, list):
                    keywords = [matched_cat.lower()]
                else:
                    keywords = [str(k) for k in keywords if k]

                cleaned_cats.append(
                    {
                        "category": matched_cat,
                        "reason": reason,
                        "keywords": keywords,
                    }
                )
        parsed_output["categories"] = cleaned_cats
    else:
        category = parsed_output.get("category")
        if isinstance(category, str) and category.strip():
            parsed_output["category"] = _match_allowed(category, ALLOWED_CATEGORIES)
        elif category is not None and not isinstance(category, str):
            parsed_output["category"] = None
        parsed_output["categories"] = []

    color = filters.get("color")
    if isinstance(color, str):
        filters["color"] = _match_allowed(color, ALLOWED_COLORS)

    parsed_output["language"] = _detect_language(message, parsed_output.get("language"))

    return parsed_output


def parse_model_output(message: str, model_output: str) -> object:
    """Parse model JSON and apply deterministic service normalizations."""
    return postprocess_model_output(message, decode_model_output(model_output))


class ChatbotService:
    """Orchestrates request understanding via an LLM adapter and optional product retrieval."""

    def __init__(
        self,
        adapter: BaseModelAdapter,
        retrieval_client: BaseRetrievalClient | None = None,
        max_retries: int = 1,
        retrieval_top_k: int = 5,
        retrieval_per_category_limit: int = 3,
    ):
        self.adapter = adapter
        self.retrieval_client = retrieval_client or DisabledRetrievalClient()
        self.max_retries = max(0, max_retries)
        self.retrieval_top_k = retrieval_top_k
        self.retrieval_per_category_limit = retrieval_per_category_limit
        self._json_schema = ShoppingRequest.model_json_schema()

    async def understand_request(self, message: str) -> tuple[ShoppingRequest, float]:
        """Convert a customer message into a validated ShoppingRequest and total latency."""
        if not message.strip():
            raise ValueError("Customer message cannot be empty.")

        total_latency = 0.0
        prompt_message = message
        last_error: Exception | None = None

        for attempt in range(self.max_retries + 1):
            raw_output, latency = await self.adapter.run_query(
                user_message=prompt_message,
                system_prompt=SYSTEM_PROMPT,
                json_schema=self._json_schema,
            )
            total_latency += latency

            try:
                parsed_output = parse_model_output(message, raw_output)
                if not isinstance(parsed_output, dict):
                    raise LLMResponseError(
                        "Model response must contain a JSON object."
                    )
                validated = ShoppingRequest.model_validate(parsed_output)
                return validated, total_latency
            except (ModelJSONError, LLMResponseError, ValidationError) as exc:
                last_error = exc
                if attempt < self.max_retries:
                    prompt_message = (
                        f"Original customer message:\n{message}\n\n"
                        f"Your previous output failed validation with this error:\n{exc}\n\n"
                        "Return ONLY a corrected valid JSON object matching the ShoppingRequest schema."
                    )
                    continue
                raise LLMResponseError(
                    f"Model output failed schema validation after {attempt + 1} attempt(s): {exc}"
                ) from exc

        raise LLMResponseError(f"Unexpected chatbot failure: {last_error}")

    async def handle_chat(self, request: ChatRequest) -> ChatResponse:
        """
        Process a ChatRequest across all 4 query cases:
          1. Occasion-based (multiple inferred categories -> bundle retrieval)
          2. Specific product (inferred/explicit category -> category-filtered retrieval)
          3. Ambiguous / too vague (clarifying_question -> skips retrieval)
          4. Open / attribute-only (category=None -> unfiltered or non-category filtered retrieval)
        """
        parsed_request, latency_seconds = await self.understand_request(request.message)

        # Case 3: Ambiguous -> ask clarifying question, do NOT call retrieval
        if parsed_request.clarifying_question:
            return ChatResponse(
                status="clarification_needed",
                session_id=request.session_id,
                parsed_request=parsed_request,
                clarifying_question=parsed_request.clarifying_question,
                meta=ResponseMeta(
                    provider=self.adapter.provider,
                    model=self.adapter.model_name,
                    latency_ms=round(latency_seconds * 1000, 2),
                    retrieval_enabled=self.retrieval_client.enabled,
                    filter_mode=None,
                ),
            )

        products: list[RetrievedProduct] = []
        category_plans: list[CategoryPlan] = []
        estimated_total: float | None = None
        within_budget: bool | None = None
        filter_mode: str | None = None

        if self.retrieval_client.enabled:
            if parsed_request.request_type == "occasion_based" and parsed_request.categories:
                # Case 1: Occasion-based -> retrieve per inferred category
                total_budget = parsed_request.budget.max
                per_cat_budget = (
                    (total_budget / len(parsed_request.categories))
                    if total_budget
                    else None
                )
                running_total = 0.0
                for cat_rec in parsed_request.categories:
                    query_text = (
                        " ".join(cat_rec.keywords).strip()
                        or f"{cat_rec.category} {parsed_request.occasion or ''}".strip()
                    )
                    cat_filters = {
                        "category": cat_rec.category,
                        "color": parsed_request.filters.color,
                        "brand": parsed_request.filters.brand,
                        "size": parsed_request.filters.size,
                        "gender": parsed_request.filters.gender,
                        "price_min": parsed_request.budget.min,
                        "price_max": per_cat_budget or total_budget,
                    }
                    cat_products, cat_mode = await self.retrieval_client.retrieve(
                        query=query_text,
                        top_k=self.retrieval_per_category_limit,
                        filters=cat_filters,
                    )
                    if cat_products and cat_products[0].price is not None:
                        running_total += cat_products[0].price
                    category_plans.append(
                        CategoryPlan(
                            category=cat_rec.category,
                            reason=cat_rec.reason,
                            keywords=cat_rec.keywords,
                            filter_mode=cat_mode,
                            products=cat_products,
                        )
                    )
                estimated_total = round(running_total, 2)
                within_budget = (
                    (estimated_total <= total_budget) if total_budget is not None else True
                )
                filter_mode = "occasion_bundle"
            else:
                # Case 2 (category specified/inferred) OR Case 4 (open / category=None)
                query_text = parsed_request.search_query or request.message
                search_filters = {
                    "category": parsed_request.category,
                    "color": parsed_request.filters.color,
                    "brand": parsed_request.filters.brand,
                    "size": parsed_request.filters.size,
                    "gender": parsed_request.filters.gender,
                    "price_min": parsed_request.budget.min,
                    "price_max": parsed_request.budget.max,
                }
                products, filter_mode = await self.retrieval_client.retrieve(
                    query=query_text,
                    top_k=self.retrieval_top_k,
                    filters=search_filters,
                )

        return ChatResponse(
            status="ready",
            session_id=request.session_id,
            parsed_request=parsed_request,
            clarifying_question=None,
            products=products,
            category_plans=category_plans,
            estimated_total=estimated_total,
            within_budget=within_budget,
            meta=ResponseMeta(
                provider=self.adapter.provider,
                model=self.adapter.model_name,
                latency_ms=round(latency_seconds * 1000, 2),
                retrieval_enabled=self.retrieval_client.enabled,
                filter_mode=filter_mode,
            ),
        )
