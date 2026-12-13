import re
from typing import Any

_EMPTY_SENTINELS = {"none", "null", "nan", "n/a", ""}

# Noisy boilerplate markers common in Myntra/e-commerce descriptions
_CARE_SPLIT_RE = re.compile(
    r"\b(?:wash\s*care|care\s*instructions?|machine\s*wash|do\s*not\s*bleach)\b",
    re.IGNORECASE,
)

# Feature prefixes that add noise to semantic text (handled via structured Qdrant filters instead)
_NOISY_FEATURE_PREFIXES = (
    "secondary color: na",
    "year:",
    "sizes:",
    "age group:",
)


def clean_str(value: Any) -> str | None:
    """Return a trimmed string or None when missing/empty."""
    if value is None:
        return None
    text = " ".join(str(value).split()).strip()
    if text.lower() in _EMPTY_SENTINELS:
        return None
    return text


def clean_list(values: Any) -> list[str]:
    """Return a deduplicated list of clean non-empty strings."""
    if not values:
        return []
    seen: set[str] = set()
    result: list[str] = []
    for item in values:
        cleaned = clean_str(item)
        if cleaned and cleaned.lower() not in seen:
            seen.add(cleaned.lower())
            result.append(cleaned)
    return result


def clean_description(value: Any, max_chars: int = 400) -> str | None:
    """Strip HTML tags and repetitive wash-care boilerplate from product descriptions."""
    text = clean_str(value)
    if not text:
        return None
    # Remove any stray HTML tags
    text = re.sub(r"<[^>]+>", " ", text)
    text = " ".join(text.split()).strip()
    # Trim wash-care boilerplate while keeping descriptive text before it
    match = _CARE_SPLIT_RE.search(text)
    if match:
        before = text[: match.start()].strip(" -:,;|.")
        text = before if len(before) >= 15 else ""
    if not text:
        return None
    return text[:max_chars].strip()


def prepare_product_text(product: dict[str, Any]) -> str:
    """
    Build a clean semantic text representation for a product.

    Prioritizes the specific leaf subcategory (e.g. Shirts, Sports Shoes, Dresses),
    strips wash-care boilerplate, and excludes numeric fields (price, rating) which
    stay in Qdrant payloads for exact filtering.
    """
    title = clean_str(product.get("title"))
    domain = clean_str(product.get("domain"))
    category = clean_str(product.get("category"))
    subcategory = clean_str(product.get("subcategory"))
    categories = clean_list(product.get("categories"))
    brand = clean_str(product.get("brand"))
    gender = clean_str(product.get("gender"))
    style = clean_str(product.get("style"))
    material = clean_str(product.get("material"))
    colors = clean_list(product.get("colors"))
    raw_features = clean_list(product.get("features"))
    features = [
        f
        for f in raw_features
        if not any(f.lower().startswith(prefix) for prefix in _NOISY_FEATURE_PREFIXES)
    ]
    description = clean_description(product.get("description"))

    lines: list[str] = []
    if title:
        lines.append(f"Product: {title}")
    if subcategory:
        lines.append(f"Type: {subcategory}")
    if category and category != subcategory:
        lines.append(f"Category: {category}")
    elif not subcategory and categories:
        lines.append(f"Categories: {', '.join(categories)}")
    if domain:
        lines.append(f"Domain: {domain}")
    if brand:
        lines.append(f"Brand: {brand}")
    if gender:
        lines.append(f"Gender: {gender}")
    if style:
        lines.append(f"Style: {style}")
    if material:
        lines.append(f"Material: {material}")
    if colors:
        lines.append(f"Colors: {', '.join(colors)}")
    if features:
        lines.append(f"Features: {'; '.join(features[:6])}")
    if description:
        lines.append(f"Description: {description}")

    return "\n".join(lines)


def build_qdrant_payload(product: dict[str, Any]) -> dict[str, Any]:
    """Build the structured Qdrant point payload for filtering and display."""
    price = product.get("price")
    rating = product.get("rating")
    rating_count = product.get("rating_count")

    categories = clean_list(product.get("categories"))
    category = clean_str(product.get("category")) or (categories[0] if categories else None)
    subcategory = clean_str(product.get("subcategory"))
    if subcategory is None and len(categories) > 1:
        subcategory = categories[-1]

    return {
        "product_id": int(product["product_id"]),
        "title": clean_str(product.get("title")) or "",
        "domain": clean_str(product.get("domain")),
        "category": category,
        "subcategory": subcategory,
        "categories": categories,
        "brand": clean_str(product.get("brand")),
        "description": clean_str(product.get("description")),
        "price": float(price) if price is not None else None,
        "currency": clean_str(product.get("currency")) or "EGP",
        "rating": float(rating) if rating is not None else None,
        "rating_count": int(rating_count) if rating_count is not None else 0,
        "image_url": clean_str(product.get("image_url")),
        "colors": clean_list(product.get("colors")),
        "sizes": clean_list(product.get("sizes")),
        "gender": clean_str(product.get("gender")),
        "style": clean_str(product.get("style")),
        "material": clean_str(product.get("material")),
    }
