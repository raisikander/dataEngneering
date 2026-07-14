"""
cleaner.py
----------
Staging se raw records leta hai aur teen cheezein saaf karta hai:
    1. name          -> extra whitespace / newlines hata ke
    2. price         -> "£8.95" jaisi string se float 8.95 nikaalna
    3. availability   -> alag-alag wording ko fixed categories mein map karna

Har cleaning function chhota aur single-purpose hai taake unit-test karna
aasan ho.
"""

import json
import re
from datetime import datetime, timezone

from . import config
from .logger import get_logger

logger = get_logger(__name__)


def clean_name(raw_name: str) -> str:
    """Whitespace/newlines hatao, extra spaces collapse karo."""
    if not raw_name:
        return "Unknown Product"
    return re.sub(r"\s+", " ", raw_name).strip()


def clean_price(raw_price: str) -> float | None:
    """
    '£8.95', 'GBP 8.95' jaise formats se sirf number nikaalta hai.
    Price na mile to None (DB mein NULL), galat 0.0 nahi.
    """
    if not raw_price:
        return None

    match = re.search(r"(\d+[.,]?\d*)", raw_price)
    if not match:
        return None

    number_text = match.group(1).replace(",", "")
    try:
        return round(float(number_text), 2)
    except ValueError:
        return None


def clean_availability(raw_availability: str) -> str:
    """
    Website alag-alag wording use karti hai stock ke liye. Hum unhe
    teen clean categories mein normalize karte hain.
    """
    if not raw_availability:
        return "unknown"

    text = raw_availability.strip().lower()

    out_of_stock_signals = ["sold out", "out of stock", "unavailable", "notify me"]
    low_stock_signals = ["only", "left", "limited", "low stock"]

    if any(signal in text for signal in out_of_stock_signals):
        return "out_of_stock"
    if any(signal in text for signal in low_stock_signals):
        return "low_stock"
    if "in stock" in text or "add to bag" in text or "add to cart" in text:
        return "in_stock"

    return "unknown"


def clean_record(raw_record: dict) -> dict:
    """Ek raw scraped record ko fully clean record mein convert karta hai."""
    return {
        "name": clean_name(raw_record.get("raw_name", "")),
        "price": clean_price(raw_record.get("raw_price", "")),
        "availability": clean_availability(raw_record.get("raw_availability", "")),
        "scraped_at": raw_record.get("scraped_at"),
    }


def clean_batch(raw_products: list[dict]) -> list[dict]:
    """Poori list clean karta hai, aur duplicate names hata deta hai."""
    seen_names = set()
    cleaned_products = []

    for raw_product in raw_products:
        product = clean_record(raw_product)
        if product["name"] in seen_names:
            continue
        seen_names.add(product["name"])
        cleaned_products.append(product)

    return cleaned_products


def dump_to_cleaned(cleaned_products: list[dict]) -> str:
    """Cleaned data ka bhi ek snapshot data/cleaned/ folder mein save karta
    hai — DB ke ilawa file-based record rakhna acha practice hai."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    file_path = config.cleaned_dir / f"toners_cleaned_{timestamp}.json"

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(cleaned_products, f, indent=2, ensure_ascii=False)

    logger.info("Cleaned snapshot likhi gayi: %s", file_path)
    return str(file_path)
