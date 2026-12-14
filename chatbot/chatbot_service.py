import json
import os
import re
from copy import deepcopy

import requests
from dotenv import load_dotenv
from pydantic import ValidationError

from schemas import Budget, ProductFilters, ShoppingRequest

load_dotenv()

# Switch between "ollama" (local Qwen 2.5) and "groq" (Groq API Qwen 3.8).
PROVIDER = os.getenv("LLM_PROVIDER", "ollama")  # "ollama" or "groq"
print(f"Using LLM Provider: {PROVIDER.upper()}")

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:7b-instruct"
REQUEST_TIMEOUT = (5, 120)  # (connect, read) in seconds
KEEP_ALIVE = "30m"          # keep the model loaded between requests
GENERATION_OPTIONS = {
    "temperature": 0,
    "num_ctx": 4096,      # the system prompt must not be cut off
    "num_predict": 1200,  # upper limit for runaway output
}

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL_NAME = "qwen/qwen3.8-27b"
GROQ_MAX_TOKENS = 1200
GROQ_REASONING_EFFORT = "none"
# Lightweight Rephrase-and-Respond: the model first restates the message in one
# short English line, then extracts, in the same call. It costs a few output
# tokens. Set to False to compare accuracy and speed.
USE_RAR = True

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

COLOR_ALIASES = {
    "navy": "Navy Blue", "gray": "Grey", "offwhite": "Off White",
    "multicolor": "Multi", "multicolour": "Multi",
}
GENDER_ALIASES = {
    "men": "Men", "man": "Men", "male": "Men",
    "women": "Women", "woman": "Women", "female": "Women",
    "boys": "Boys", "boy": "Boys", "girls": "Girls", "girl": "Girls",
    "unisex": "Unisex",
}

# --------------------------------------------------------------------------
# Prompt (zero-shot) and output schema
# --------------------------------------------------------------------------

SYSTEM_PROMPT = """You are Savi, the request-understanding component of a shopping assistant in Egypt.
Turn the customer's message into one JSON object. The message may be English, Arabic, Egyptian Arabic, or Franco-Arabic (Arabic in Latin letters, where 2=ء 3=ع 5=خ 7=ح 9=ق; e.g. "3ayz kotshy abyad" = "I want white sneakers").

STEP 1 - request_type
- "specific_product": the customer names the product or ingredient to buy, even if they also say what it is for ("a dress for a wedding").
  Set category and search_query (short English product keywords). categories = [].
- "occasion_based": the customer gives an event, trip, goal or meal and wants to know what to buy ("I have a wedding", "عايز اعمل مكرونة بشاميل").
  If no single product is named (outfit, طقم, لبس, "something warm"), use occasion_based.
  This includes asking for general "things" for something: "عايزة حاجات عشان مسافرة", "محتاج حاجات للجامعة", "3ayza 7agat lel safar" are all occasion_based.
  Set category = null and search_query = null. Fill categories with every clearly useful category (for a meal: its main ingredients).
  Each item has: category (from the list), reason (one short sentence specific to that category saying why it helps; write a different reason for each category and do not repeat the message), keywords (1-4 short English search words).

STEP 2 - entities. Use only what the message says or clearly implies; otherwise null, or [] for lists.
- occasion: the event, trip or meal, as 1-3 English words, never Arabic, with no person or extra details ("wedding", not "brother's wedding"; "beach", not "beach vacation").
- already_owned_items: things the customer says they ALREADY HAVE, as short English nouns. Never recommend their categories. Things they want, and events ("I have a wedding"), are not owned items.
- filters describe only the wanted item, never items the customer already owns. filters.color: from the color list. filters.brand: only if named. filters.size: only if stated. filters.gender: "Men", "Women", "Boys", "Girls" or "Unisex", only if stated or clear from who it is for (mom, مراتي, sister -> Women; dad, ابني, brother -> Men); for wearables bought for themselves, عايزة/محتارة/3ayza = Women, عايز/محتار/3ayz = Men.
- budget: "under / أقل من / a2al men 2000" -> max 2000; "over / أكتر من 500" -> min 500; "between 500 and 1500" -> both. Currency "EGP" unless another is stated.
- clarifying_question: only when no product, occasion or goal can be understood ("can you help me shop?"). Then request_type = "occasion_based" and categories = []. Otherwise null.

Write reason and clarifying_question in the reply language given with the message. category and color values are always exact English names from the lists.

Egyptian / Franco words: كوتشي, kotshy = Sports Shoes; جزمة, gazma = shoes; فستان, fostan = Dresses; بدلة, badla = Blazers; شنطة, shanta = bag; ساعة, sa3a = watch; سماعة, samma3a = Headphones; طرحة = Scarves; شبشب = Flip Flops; صب = Speakers; زينة = Party Supplies; كحلي, ko7ly = Navy Blue; اسود, eswed = Black; ابيض, abyad = White; احمر, a7mar = Red.

Return only the JSON object.
"""

if USE_RAR:
    SYSTEM_PROMPT += (
        "\nFirst field, rephrased_request: restate the message as one clear English "
        "sentence, keeping every detail and adding none. Base the other fields on it "
        "and on the original message.\n"
    )

SYSTEM_PROMPT += (
    "\nAllowed categories: " + ", ".join(ALLOWED_CATEGORIES)
    + "\nAllowed colors: " + ", ".join(ALLOWED_COLORS)
)


def _build_output_schema() -> dict:
    """JSON schema that Ollama enforces while generating (Ollama 0.5+)."""
    def nullable(kind: str) -> dict:
        return {"type": [kind, "null"]}

    def obj(properties: dict) -> dict:
        return {"type": "object", "properties": properties,
                "required": list(properties), "additionalProperties": False}

    category = {"type": "string", "enum": ALLOWED_CATEGORIES}
    color = {"anyOf": [{"type": "string", "enum": ALLOWED_COLORS}, {"type": "null"}]}
    text = {"type": "string"}
    texts = {"type": "array", "items": text}

    properties = {"rephrased_request": text} if USE_RAR else {}
    properties.update({
        "request_type": {"type": "string",
                         "enum": ["specific_product", "occasion_based"]},
        "category": {"anyOf": [category, {"type": "null"}]},
        "search_query": nullable("string"),
        "occasion": nullable("string"),
        "already_owned_items": texts,
        "categories": {"type": "array", "items": obj(
            {"category": category, "reason": text, "keywords": texts})},
        "clarifying_question": nullable("string"),
        "filters": obj({name: (color if name == "color" else nullable("string"))
                for name in ProductFilters.model_fields
                if name != "occasion"}),
        "budget": obj({"min": nullable("number"), "max": nullable("number"),
                       "currency": text})
    })
    return obj(properties)


OUTPUT_SCHEMA = _build_output_schema()

# --------------------------------------------------------------------------
# Errors
# --------------------------------------------------------------------------

class OllamaConnectionError(RuntimeError):
    """Raised when the local Ollama service cannot be reached."""


class OllamaTimeoutError(OllamaConnectionError):
    """Raised when an Ollama request exceeds its timeout."""


class OllamaResponseError(RuntimeError):
    """Raised when Ollama returns an unexpected API response."""


class ModelJSONError(OllamaResponseError):
    """Raised when the model response content is not valid JSON."""


class GroqAPIError(RuntimeError):
    """Raised when a Groq API request fails or returns an unexpected response."""


# --------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------

_ARABIC_LETTER = re.compile(r"[\u0621-\u064A]")
_LATIN_LETTER = re.compile(r"[a-z]", re.IGNORECASE)
_ARABIC_DIACRITICS = re.compile(r"[\u064B-\u065F\u0670\u0640]")
_ARABIC_FOLD = str.maketrans("أإآىة٠١٢٣٤٥٦٧٨٩٫", "ااايه0123456789.")
_FRANCO = re.compile(
    r"\b(?:[a-z]+[2379][a-z]+|3a(?:yz|yez|yza|wz|wza|ndi|ndy|shan)|7aga|"
    r"ayez|ayza|ayz|awez|m7tag\w*|mehtag\w*|kotshy|kotchi|gazma|fostan|shanta)\b",
    re.IGNORECASE,
)


def _normalize(text: str) -> str:
    """Normalize text for matching only. The model sees the original message."""
    text = _ARABIC_DIACRITICS.sub("", text.casefold()).translate(_ARABIC_FOLD)
    return re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)  # 1,500 -> 1500


def _detect_language(message: str) -> str:
    has_arabic = bool(_ARABIC_LETTER.search(message))
    has_latin = bool(_LATIN_LETTER.search(message))
    if has_arabic:
        return "mixed" if has_latin else "ar"
    return "mixed" if _FRANCO.search(message) else "en"


def _match_allowed(value: object, allowed: list[str]) -> str | None:
    """Return the allowed value equal to `value` ignoring case/spacing, else None."""
    if not isinstance(value, str):
        return None
    wanted = " ".join(value.casefold().split())
    return next((item for item in allowed if item.casefold() == wanted), None)


def _clean_text(value: object) -> str | None:
    """Return a stripped string, or None for empty and "null"-like values."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        value = str(value)
    if not isinstance(value, str):
        return None
    value = value.strip()
    return None if value.casefold() in {"", "null", "none", "n/a"} else value


# --------------------------------------------------------------------------
# Product terms and already-owned items
# --------------------------------------------------------------------------

_SHOES = ["Formal Shoes", "Casual Shoes", "Sports Shoes"]

# Words customers use, per category. The category name itself is added below.
CATEGORY_SYNONYMS = {
    "Tableware & Dinnerware": ["plate", "dish", "dishes", "cutlery", "spoon", "fork", "طبق", "طبقة", "اطباق", "صحون", "مواعين", "atba2"],
    "Formal Shoes": ["shoe", "formal shoe", "جزمة", "حذاء", "شوز", "gazma"],
    "Casual Shoes": ["shoe", "sneaker", "كوتشي", "شوز", "حذاء", "جزمة", "gazma", "kotshy", "kotchi"],
    "Sports Shoes": ["shoe", "sneaker", "running shoe", "كوتشي", "حذاء رياضي", "حذاء", "جزمة", "شوز", "gazma", "kotshy", "kotchi"],
    "Heels": ["heel", "high heel", "كعب"],
    "Flats": ["flat shoes", "باليرينا"],
    "Sandals": ["sandal", "صندل"],
    "Flip Flops": ["flip flop", "slipper", "شبشب", "سليبر"],
    "Blazers": ["blazer", "suit", "بدلة", "بليزر", "badla"],
    "Shirts": ["shirt", "قميص", "قمصان", "2amis"],
    "Tshirts": ["tshirt", "t-shirt", "t shirt", "تيشيرت", "تيشرت", "تي شيرت"],
    "Jeans": ["jeans", "جينز"],
    "Trousers": ["trouser", "pants", "بنطلون", "bantalon"],
    "Dresses": ["dress", "dresses", "فستان", "فساتين", "دريس", "fostan"],
    "Ties": ["tie", "كرافتة", "كرافات", "ربطة عنق"],
    "Watches": ["watch", "watches", "ساعة", "ساعات", "sa3a"],
    "Smartwatches": ["smartwatch", "smart watch", "ساعة سمارت", "ساعة ذكية"],
    "Headphones": ["headphone", "earphone", "سماعة", "سماعات", "samma3a"],
    "Speakers": ["speaker", "صب", "مكبر صوت"],
    "Candles": ["candle", "شمع", "شموع"],
    "Sunglasses": ["sunglasses", "sun glasses", "نظارة شمس", "نضارة شمس", "نظارة", "نضارة"],
    "Backpacks": ["backpack", "شنطة ظهر", "باك باك"],
    "Handbags": ["handbag", "purse", "شنطة يد", "شنطة حريمي"],
    "Laptop Bag": ["laptop bag", "شنطة لابتوب"],
    "Power Banks": ["power bank", "powerbank", "باور بانك"],
    "Lighting & Fairy Lights": ["fairy lights", "lights", "lighting", "حبل نور", "اضاءة"],
    "Party Supplies": ["party supplies", "balloon", "decorations", "زينة", "بلالين"],
    "Rice & Grains": ["rice", "grain", "lentils", "ارز", "رز", "حبوب", "عدس", "roz"],
    "Pasta & Noodles": ["pasta", "noodles", "spaghetti", "مكرونة", "نودلز", "اسباجتي", "makarona"],
    "Oils & Ghee": ["oil", "ghee", "butter", "زيت", "سمنة", "زبدة"],
    "Dairy & Eggs": ["milk", "cheese", "egg", "yogurt", "لبن", "حليب", "جبنة", "بيض", "زبادي"],
    "Meat & Poultry": ["meat", "chicken", "beef", "poultry", "لحمة", "لحم", "فراخ", "دجاج"],
    "Bakery & Bread": ["bread", "flour", "عيش", "خبز", "دقيق"],
    "Sauces & Condiments": ["sauce", "tomato paste", "صلصة", "صوص"],
    "Spices & Seasonings": ["spices", "seasoning", "salt", "pepper", "بهارات", "توابل", "ملح", "فلفل"],
    "Vegetables": ["vegetable", "onion", "tomato", "tomatoes", "garlic", "خضار", "بصل", "طماطم", "توم", "ثوم"],
}


def _term_pattern(term: str) -> re.Pattern:
    """Whole-word pattern: English plurals, Arabic prefixes such as و / ال / لل."""
    term = _normalize(term)
    if _ARABIC_LETTER.search(term):
        return re.compile(rf"(?<!\w)[وفبك]?(?:ال|لل|ل)?{re.escape(term)}(?!\w)")
    return re.compile(rf"(?<!\w){re.escape(term)}(?:s|es)?(?!\w)")


def _build_term_index() -> list[tuple[re.Pattern, set[str]]]:
    terms: dict[str, set[str]] = {}
    for category in ALLOWED_CATEGORIES:
        for term in [category, *CATEGORY_SYNONYMS.get(category, [])]:
            terms.setdefault(_normalize(term), set()).add(category)
    for term in ("shoes", "جزمة", "حذاء", "gazma"):
        terms.setdefault(_normalize(term), set()).update(_SHOES)
    return [(_term_pattern(term), categories) for term, categories in terms.items()]


_TERM_INDEX = _build_term_index()  # compiled once, at import


def _find_terms(text: str) -> list[tuple[int, int, set[str]]]:
    """Product terms in normalized text. The longest term wins on overlap,
    so "smart watch" is not also read as "watch"."""
    hits = [(m.start(), m.end(), categories)
            for pattern, categories in _TERM_INDEX
            for m in pattern.finditer(text)]
    hits.sort(key=lambda hit: hit[0] - hit[1])
    kept = []
    for start, end, categories in hits:
        if all(end <= s or start >= e for s, e, _ in kept):
            kept.append((start, end, categories))
    return sorted(kept, key=lambda hit: hit[0])


def _categories_for(text: str) -> set[str]:
    return set().union(*(c for _, _, c in _find_terms(_normalize(text))))


_OWNERSHIP = re.compile(
    r"(?<!\w)(?:(?:i )?already (?:have|got|own|bought)|(?:he|she) (?:already )?has(?! to\b| no\b)|"
    r"i have(?! to\b| no\b)|"
    r"i(?:'ve| have) got|i own|و?معايا|و?عندي|اشتريت|3andi|3andy|ma3aya|m3aya)(?!\w)"
)
_NEGATION = re.compile(r"(?:\bnot|n't|\bمش|\bما|\bmesh|\bmsh)\s*$")
_CLAUSE_END = re.compile(
    r"[.!?؟;\n]|(?<!\w)(?:but|so|need|want|looking|buy|get|بس|لكن|محتاج\w*|"
    r"عايز\w*|عاوز\w*|ناقص\w*|3ayz\w*|3ayez|m7tag\w*|bas)(?!\w)"
)
_LIST_SEPARATOR = re.compile(r",|،|\band\b|\bw\b|(?<!\w)و\s*")


def _extract_owned_items(message: str) -> list[str]:
    """Product words that directly follow an ownership phrase."""
    text = _normalize(message)
    owned = []
    for match in _OWNERSHIP.finditer(text):
        if _NEGATION.search(text[:match.start()]):
            continue
        clause = _CLAUSE_END.split(text[match.end():])[0]
        for chunk in _LIST_SEPARATOR.split(clause):
            if not chunk.strip():
                continue
            start_of_chunk = " ".join(chunk.split()[:4])
            hits = _find_terms(start_of_chunk)
            if not hits:
                break  # "I have a wedding": not a product, so stop
            owned.extend(start_of_chunk[s:e] for s, e, _ in hits)
    return owned


# --------------------------------------------------------------------------
# Budget
# --------------------------------------------------------------------------

# A number, optionally "k" or "الف", that is not a size, age or weight.
_AMOUNT = (
    r"(\d+(?:\.\d+)?)(?![\d.])\s*(k\b|الف(?!\w))?"
    r"(?!\s*(?:kg|kilo|gm\b|gram|cm\b|inch|year|month|day|hour|liter|"
    r"سنه|سنين|كيلو|جرام|لتر|يوم|ساعه|"
    r"people|person|piece|pcs|افراد|اشخاص|شخص|قطع))"
)
_RANGE_BUDGET = re.compile(
    rf"(?<!\w)(?:between|from|بين|من|ben|been)\s+{_AMOUNT}\s*(?:egp|le|جنيه)?\s*"
    rf"(?:and|to|-|و|ل|الي|لحد|le|w|l)\s*{_AMOUNT}"
)
_MAX_BUDGET = re.compile(
    r"(?<!\w)(?:under|below|less than|max(?:imum)?(?: of)?|up to|budget(?: is| of)?|"
    r"و?مش (?:اكتر|ازيد) من|و?ما? ?يزيدش عن|(?:no|not) (?:more than|over)|msh aktar m[ie]n|اقل من|تحت|في حدود|بحد اقصي|اخري|"
    r"ميزانيتي|الميزانيه|a2al m[ie]n|a5ri|ta7t)"
    rf"\s*:?\s*{_AMOUNT}"
)
_MIN_BUDGET = re.compile(
    r"(?<!\w)(?<!no )(?<!not )(?<!msh )(?:over|above|more than|at least|min(?:imum)?(?: of)?|"
    r"(?<!مش )(?:اكتر|ازيد) من|علي الاقل|aktar m[ie]n)"
    rf"\s*{_AMOUNT}"
)
_NOT_PRICE_BEFORE = re.compile(r"(?:size|age|aged|مقاس|سن|عمر|ma2as)\s*$")
_NUMBER_WORDS = re.compile(
    r"\b(?:hundred|thousand|grand)\b|الف|الاف|ميه|مائه|مئه|متين|alf|alfen|meya"
)


def _amount(number: str, suffix: str | None) -> float:
    return float(number) * (1000 if suffix else 1)


def _search_price(pattern: re.Pattern, text: str) -> re.Match | None:
    return next((m for m in pattern.finditer(text)
                 if not _NOT_PRICE_BEFORE.search(text[:m.start()])), None)


def _normalize_budget(message: str, raw: object) -> dict:
    """Explicit price phrases win. Model-only numbers must appear in the message."""
    text = _normalize(message)
    raw = raw if isinstance(raw, dict) else {}
    low = high = None

    if match := _search_price(_RANGE_BUDGET, text):
        low = _amount(match[1], match[2] or match[4])  # "من 1 ل 2 الف"
        high = _amount(match[3], match[4])
    else:
        if match := _search_price(_MAX_BUDGET, text):
            high = _amount(match[1], match[2])
        if match := _search_price(_MIN_BUDGET, text):
            low = _amount(match[1], match[2])

    if low is None and high is None:
        stated = {_amount(n, s) for n, s in
                  re.findall(r"(\d+(?:\.\d+)?)\s*(k\b|الف)?", text)}
        has_words = bool(_NUMBER_WORDS.search(text))

        def grounded(value: object) -> float | None:
            try:
                number = float(value)
            except (TypeError, ValueError):
                return None
            return number if number >= 0 and (number in stated or has_words) else None

        low, high = grounded(raw.get("min")), grounded(raw.get("max"))

    if low is not None and high is not None and low > high:
        low, high = high, low

    if re.search(r"\$|\busd\b|dollar|دولار", text):
        currency = "USD"
    elif re.search(r"€|\beur\b|euro|يورو", text):
        currency = "EUR"
    elif re.search(r"\bsar\b|riyal|ريال", text):
        currency = "SAR"
    else:
        currency = Budget.model_fields["currency"].default

    return {"min": low, "max": high, "currency": currency}


# --------------------------------------------------------------------------
# Occasion fallback (used only when the model returns no occasion)
# --------------------------------------------------------------------------

def _occasion_pattern(english: str, arabic: str) -> re.Pattern:
    return re.compile(
        rf"(?<!\w)(?:(?:{english})(?!\w)|[وفب]?(?:ال|لل|ل)?(?:{arabic})(?!\w))"
    )


# Arabic is written in normalized form (ا for أ, ه for ة). Order matters.
OCCASION_MAPPINGS = [
    (_occasion_pattern("job interview|interview", "انترفيو|مقابله عمل|مقابله شغل"), "job interview"),
    (_occasion_pattern("graduation(?: party)?", "تخرج"), "graduation party"),
    (_occasion_pattern("wedding|farah", "فرح|زفاف|عرس"), "wedding"),
    (_occasion_pattern("engagement|5otoba|khotoba", "خطوبه"), "engagement"),
    (_occasion_pattern("birthday|3id milad|eid milad", "عيد ميلاد"), "birthday"),
    (_occasion_pattern("eid", "عيد"), "eid"),
    (_occasion_pattern("university|college|gam3a", "جامعه|كليه"), "university"),
    (_occasion_pattern("for work|office|shoghl", "شغل|مكتب"), "work"),
    (_occasion_pattern("party", "حفله|سهره"), "party"),
    (_occasion_pattern("hiking", "هايكنج|هايكينج"), "hiking"),
    (_occasion_pattern("travel(?:l?ing)?|safar|mesaf(?:er|ra)", "سفر|رحله|مسافر|مسافره|مسافرين|هسافر"), "travel"),
    (_occasion_pattern("everyday|daily use", "يومي|خروجات يوميه"), "everyday"),
    (_occasion_pattern("beach|masyaf", "بحر|مصيف|شاطي|شاطئ"), "beach"),
    (_occasion_pattern("gym|workout|training|tamrin", "تمرين|جيم"), "sports / training"),
    (_occasion_pattern("gift|hed[e]?ya", "هديه"), "gift"),
    (_occasion_pattern("school", "مدرسه"), "school"),
    (_occasion_pattern("ramadan", "رمضان"), "ramadan"),
]


def _extract_explicit_occasion(message: str) -> str | None:
    text = _normalize(message)
    return next((name for pattern, name in OCCASION_MAPPINGS
                 if pattern.search(text)), None)


# --------------------------------------------------------------------------
# Model call
# --------------------------------------------------------------------------

_SESSION = requests.Session()


def _build_messages(message: str, system_prompt: str) -> list[dict]:
    reply_language = ("English" if _detect_language(message) == "en"
                      else "Egyptian Arabic, in Arabic script")
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content":
            f"Reply language: {reply_language}\nCustomer message: {message.strip()}"},
    ]


def _call_ollama(messages: list[dict], model_name: str) -> str:
    payload = {
        "model": model_name,
        "stream": False,
        "format": OUTPUT_SCHEMA,
        "keep_alive": KEEP_ALIVE,
        "options": GENERATION_OPTIONS,
        "messages": messages,
    }

    try:
        response = _SESSION.post(OLLAMA_URL, json=payload, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
    except requests.Timeout as exc:
        raise OllamaTimeoutError("Ollama request timed out.") from exc
    except requests.RequestException as exc:
        raise OllamaConnectionError(
            "Ollama request failed. Check that Ollama is running, up to date, "
            f"and the model is downloaded. Details: {exc}"
        ) from exc

    try:
        response_data = response.json()
        model_output = response_data["message"]["content"]
    except (ValueError, KeyError, TypeError) as exc:
        raise OllamaResponseError(
            "Ollama returned an unexpected response format."
        ) from exc

    if not isinstance(model_output, str):
        raise OllamaResponseError("Ollama response content must be a string.")
    if response_data.get("done_reason") == "length":
        raise ModelJSONError("Model output was cut off. Increase num_predict.")

    return model_output


def _call_groq(messages: list[dict], model_name: str) -> str:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise GroqAPIError(
            "GROQ_API_KEY environment variable is not set. "
            "Set it before calling the Groq API."
        )

    payload = {
        "model": model_name,
        "messages": messages,
        "temperature": 0,
        "max_tokens": GROQ_MAX_TOKENS,
        "reasoning_effort": GROQ_REASONING_EFFORT,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "shopping_request",
                "strict": True,
                "schema": OUTPUT_SCHEMA,
            },
        },
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    for attempt in range(2):
        try:
            response = _SESSION.post(
                GROQ_URL, json=payload, headers=headers, timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()
            break
        except requests.Timeout as exc:
            raise GroqAPIError("Groq API request timed out.") from exc
        except requests.RequestException as exc:
            resp = getattr(exc, "response", None)
            detail = f" Response: {resp.text}" if resp is not None else ""
            if (
                attempt == 0
                and resp is not None
                and resp.status_code == 400
                and "json_validate_failed" in resp.text
            ):
                continue
            raise GroqAPIError(f"Groq API request failed: {exc}{detail}") from exc

    try:
        response_data = response.json()
        choice = response_data["choices"][0]
        model_output = choice["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise GroqAPIError("Groq API returned an unexpected response format.") from exc

    if not isinstance(model_output, str):
        raise GroqAPIError("Groq API response content must be a string.")
    if choice.get("finish_reason") == "length":
        raise ModelJSONError("Model output was cut off. Increase GROQ_MAX_TOKENS.")

    return model_output


def get_model_output(
    message: str,
    model_name: str | None = None,
    system_prompt: str = SYSTEM_PROMPT,
    provider: str = PROVIDER,
) -> str:
    """Send a message to the configured LLM provider and return its raw response."""
    if not message.strip():
        raise ValueError("Customer message cannot be empty.")

    messages = _build_messages(message, system_prompt)
    selected = provider.strip().lower()

    if selected == "ollama":
        return _call_ollama(messages, model_name or MODEL_NAME)
    if selected == "groq":
        return _call_groq(messages, model_name or GROQ_MODEL_NAME)
    raise ValueError(f"Unsupported provider '{provider}'. Use 'ollama' or 'groq'.")


def decode_model_output(model_output: str) -> object:
    """Convert JSON string returned by the model into a Python dictionary."""
    text = model_output.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*\n?", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\n?```\s*$", "", text).strip()
    try:
        return json.loads(text)
    except (ValueError, TypeError) as exc:
        raise ModelJSONError("Model returned invalid JSON.") from exc


# --------------------------------------------------------------------------
# Post-processing
# --------------------------------------------------------------------------

def _resolve_category(value: object) -> str | None:
    """Exact catalog name, or the single category that the words point to."""
    exact = _match_allowed(value, ALLOWED_CATEGORIES)
    if exact or not isinstance(value, str):
        return exact
    found = _categories_for(value)
    return found.pop() if len(found) == 1 else None


def _english_occasion(message: str, occasion: str | None) -> str | None:
    """Occasions must be English; translate or replace "فرح", "عيد", Chinese, etc."""
    if not occasion or occasion.isascii():
        return occasion
    return _extract_explicit_occasion(occasion) or _extract_explicit_occasion(message)


# Franco words that the models sometimes misread.
_FRANCO_BROWN = re.compile(r"(?<!\w)bonn[yi](?!\w)")
_FRANCO_SHIRT = re.compile(r"(?<!\w)2ami[sc](?!\w)")


def _fix_franco_words(message: str, data: dict, filters: dict) -> None:
    """Correct "bonny" (brown) and "2amis" (shirt) in single-product requests."""
    # With owned items, the word may describe something the customer already has.
    if data["request_type"] != "specific_product" or data["already_owned_items"]:
        return
    text = _normalize(message)
    query = data.get("search_query") or ""

    if _FRANCO_BROWN.search(text):
        wrong = [w for w in (filters["color"], "bonny", "bonni") if w and w != "Brown"]
        for word in wrong:
            query = re.sub(rf"(?i)\b{re.escape(word)}\b", "brown", query)
        filters["color"] = "Brown"
        if (filters["brand"] or "").casefold() in ("bonny", "bonni"):
            filters["brand"] = None

    if _FRANCO_SHIRT.search(text) and data.get("category") != "Shirts":
        data["category"] = "Shirts"
        query = f"{(filters['color'] or '').lower()} shirt".strip()

    data["search_query"] = query or None


def _clean_filters(message: str, language: str, raw: object) -> dict:
    """Keep only schema fields and drop values that are invalid or invented."""
    raw = raw if isinstance(raw, dict) else {}
    filters = {name: _clean_text(raw.get(name)) for name in ProductFilters.model_fields}
    text = _normalize(message)

    color = filters["color"]
    if color:
        color = COLOR_ALIASES.get(color.casefold(), color)
        filters["color"] = _match_allowed(color, ALLOWED_COLORS)

    if filters["gender"]:
        filters["gender"] = GENDER_ALIASES.get(filters["gender"].casefold())
        if filters["gender"] == "Unisex" and not re.search(r"(?<!\w)unisex(?!\w)", text):
            filters["gender"] = None

    # A numeric size must be a number the customer wrote.
    size = filters["size"]
    if size and size.isdigit() and size not in re.findall(r"\d+", text):
        filters["size"] = None

    # Brands can only be checked directly in English (نايك -> Nike is valid).
    brand = filters["brand"]
    if brand and language == "en":
        squash = lambda value: re.sub(r"\W", "", value.casefold())
        if squash(brand) not in squash(message):
            filters["brand"] = None

    return filters


def _clean_recommendations(
    raw: object, owned_categories: set[str], language: str, occasion: str | None
) -> list[dict]:
    cleaned, seen, seen_reasons = [], set(), set()
    for rec in raw if isinstance(raw, list) else []:
        if not isinstance(rec, dict):
            continue
        category = _resolve_category(rec.get("category"))
        if not category or category in seen or category in owned_categories:
            continue
        seen.add(category)

        reason = _clean_text(rec.get("reason"))
        normalized_reason = _normalize(reason) if reason else ""
        # Replace missing, duplicate, or wrong-language reasons.
        if (
            not reason
            or normalized_reason in seen_reasons
            or (language == "en" and _ARABIC_LETTER.search(reason))
        ):
            reason = (f"{category} is useful for {occasion or 'this occasion'}."
                      if language == "en" else f"{category} هتفيدك في طلبك.")
        else:
            seen_reasons.add(normalized_reason)

        keywords = rec.get("keywords")
        keywords = [str(k) for k in keywords if k] if isinstance(keywords, list) else []

        cleaned.append({
            "category": category,
            "reason": reason,
            "keywords": keywords or [category.lower()],
        })
    return cleaned


_WEARABLE_CATEGORIES = set(ALLOWED_CATEGORIES[:ALLOWED_CATEGORIES.index("Headphones")])
_FEMALE_VERB = re.compile(
    r"(?<!\w)و?(?:عايزه|عاوزه|محتاجه|محتاره|3ayza|3awza|m7taga|m7tara)(?!\w)"
)
_MALE_VERB = re.compile(
    r"(?<!\w)و?(?:عايز|عاوز|محتاج|محتار|3ayz|3ayez|m7tag|m7tar)(?!\w)"
)
# Words that state the gender of the product itself.
_GENDER_WORDS = [
    (re.compile(r"(?<!\w)(?:for men|men['’]s|mens|regaly|ل?رجالي|للرجال|للرجاله)(?!\w)"), "Men"),
    (re.compile(r"(?<!\w)(?:women(?:['’]?s)?|ladies|7arimy|ل?حريمي|للستات|للسيدات|للبنات|بناتي)(?!\w)"), "Women"),
    (re.compile(r"(?<!\w)(?:boys(?:['’])?|ولادي|للولاد)(?!\w)"), "Boys"),
    (re.compile(r"(?<!\w)girls(?:['’])?(?!\w)"), "Girls"),
]
# "my sister's engagement" says whose event it is, not who the product is for.
_EVENT_OWNER = re.compile(
    r"(?:my )?(?:sister|brother|friend|cousin)(?:['’]?s['’]?)? (?:wedding|engagement|birthday|graduation|party)"
    r"|(?:خطوبه|فرح|عيد ميلاد|حفله|تخرج) (?:اختي|اخويا|صاحبتي|صاحبي)"
    r"|(?:farah|5otobet|5otoba|khotoba) (?:o5ty|okhty|a5uya|akhoya|sa7by|sa7bty)"
)
_OTHER_PERSON = re.compile(
    r"(?<!\w)[ول]{0,2}(?:ماما|بابا|اخويا|اختي|صاحبتي|صاحبي|بنتي?|ولدي?|ابني|مراتي|جوزي|خطيبتي|خطيبي)(?!\w)"
    r"|(?<!\w)(?:mom|mum|dad|brother|sister|son|daughter|nephew|niece|wife|husband|friend|"
    r"mama|baba|o5ty|o5ti|okhty|okhti|a5uya|a5oya|a5ooya|akhoya|akhooya|marati|bnty|bnti|ebny|ebni)(?!\w)"
)
_GIFT = re.compile(r"(?<!\w)(?:[ول]{0,2}هديه|gift|hedeya|hedya)(?!\w)")


def _resolve_gender(message: str, model_gender: str | None,
                    result_categories: list[str]) -> str | None:
    """Keep or set a gender only when the message gives a reason for it.

    Search must use gender for ranking only, not as a hard filter.
    """
    text = _normalize(message)
    if re.search(r"(?<!\w)unisex(?!\w)", text):
        return model_gender

    # 1. The message states it: "men's", "حريمي".
    patterns = list(_GENDER_WORDS)
    # A bare "men" counts only in English: in Franco it means "from / than".
    if _detect_language(message) == "en" and not re.search(r"(?:a2al|aktar) m[ie]n", text):
        patterns.append((re.compile(r"(?<!\w)men(?!\w)(?! *\d)"), "Men"))
    for pattern, gender in patterns:
        if pattern.search(text):
            return model_gender if (gender, model_gender) == ("Women", "Girls") else gender

    # 2. Bought for someone else: trust the model's reading of who that is.
    if _GIFT.search(text):
        return model_gender if _OTHER_PERSON.search(text) else None
    if _OTHER_PERSON.search(_EVENT_OWNER.sub(" ", text)):
        return model_gender

    # 3. Wearables for the speaker: use عايز / عايزة.
    if any(category in _WEARABLE_CATEGORIES for category in result_categories):
        if _FEMALE_VERB.search(text):
            return "Women"
        if _MALE_VERB.search(text):
            return "Men"

    # 4. No evidence.
    return None


def postprocess_model_output(message: str, parsed_output: object) -> object:
    """Turn the model's JSON into clean data that matches ShoppingRequest."""
    if not isinstance(parsed_output, dict):
        return parsed_output

    # Keep schema fields only (this also drops rephrased_request).
    data = {key: deepcopy(value) for key, value in parsed_output.items()
            if key in ShoppingRequest.model_fields}
    language = _detect_language(message)
    data["language"] = language

    request_type = data.get("request_type")
    if request_type not in ("specific_product", "occasion_based"):
        request_type = "occasion_based" if data.get("categories") else "specific_product"
    # "specific_product" with no product at all is a wrong label.
    if (request_type == "specific_product"
            and not _clean_text(data.get("category"))
            and not _clean_text(data.get("search_query"))):
        request_type = "occasion_based"
    data["request_type"] = request_type

    # Already-owned items: model result plus the explicit-phrase fallback.
    model_owned = data.get("already_owned_items")
    owned, owned_categories = [], set()
    for item in [*(model_owned if isinstance(model_owned, list) else []),
                 *_extract_owned_items(message)]:
        item = _clean_text(item)
        if not item:
            continue
        categories = _categories_for(item)
        # Skip repeats, including the same product in another language.
        if item in owned or (categories and categories <= owned_categories):
            continue
        owned.append(item)
        owned_categories |= categories
    data["already_owned_items"] = owned

    filters = _clean_filters(message, language, data.get("filters"))
    occasion = (_clean_text(data.get("occasion")) or filters["occasion"]
                or _extract_explicit_occasion(message))
    occasion = _english_occasion(message, occasion)
    data["occasion"] = filters["occasion"] = occasion
    data["filters"] = filters
    data["budget"] = _normalize_budget(message, data.get("budget"))
    question = _clean_text(data.get("clarifying_question"))

    if request_type == "occasion_based":
        data["category"] = data["search_query"] = None
        raw_recommendations = data.get("categories")
        data["categories"] = _clean_recommendations(
            raw_recommendations, owned_categories, language, occasion
        )
        if data["categories"]:
            question = None
        elif not question and (not raw_recommendations or not owned_categories):
            question = ("What are you shopping for?" if language == "en"
                        else "بتدور على إيه أو بتجهز لإيه؟")
    else:
        data["categories"] = []
        data["search_query"] = _clean_text(data.get("search_query"))
        category = _resolve_category(data.get("category"))
        if not category and data["search_query"]:
            category = _resolve_category(data["search_query"])
        data["category"] = category
        _fix_franco_words(message, data, filters)

    result_categories = (
        [r["category"] for r in data["categories"]]
        if request_type == "occasion_based"
        else ([data["category"]] if data["category"] else [])
    )
    filters["gender"] = _resolve_gender(message, filters["gender"], result_categories)

    data["clarifying_question"] = question
    return data


def parse_model_output(message: str, model_output: str) -> object:
    """Parse model JSON and apply deterministic service normalizations."""
    return postprocess_model_output(message, decode_model_output(model_output))


def understand_request(
    message: str,
    model_name: str | None = None,
    provider: str = PROVIDER,
) -> ShoppingRequest:
    """Convert a customer message into a validated shopping request."""
    raw_output = get_model_output(message, model_name=model_name, provider=provider)
    parsed_output = parse_model_output(message, raw_output)

    if not isinstance(parsed_output, dict):
        raise OllamaResponseError("Model response must contain a JSON object.")

    try:
        request = ShoppingRequest.model_validate(parsed_output)
    except ValidationError as exc:
        raise RuntimeError(
            "Ollama returned data that did not match the ShoppingRequest schema."
        ) from exc

    return request


if __name__ == "__main__":
    customer_message = input("Enter a shopping request: ")

    try:
        shopping_request = understand_request(customer_message)

        print("\nValidated shopping request:")
        print(
            json.dumps(
                shopping_request.model_dump(),
                indent=2,
                ensure_ascii=False,
            )
        )

    except (ValueError, RuntimeError) as exc:
        print(f"\nError: {exc}")