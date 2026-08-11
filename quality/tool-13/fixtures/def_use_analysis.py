"""Beniget def-use fixture with intentional dead definitions (Python 3.10)."""


def process_order(sku: str, quantity: int, price: float) -> dict[str, str | float]:
    unused_currency_symbol = "$"
    last_seen_sku = sku
    _draft_notes = "not used in return path"
    total = quantity * price
    used_sku = sku
    return {"sku": used_sku, "total": total, "seen": last_seen_sku}


def normalize_tags(tags: list[str]) -> list[str]:
    unused_prefix = "tag:"
    cleaned: list[str] = []
    for tag in tags:
        if tag:
            cleaned.append(str(tag).strip().lower())
    return cleaned
