"""jscpd duplication fixture - wholesale order path (Python 3.10)."""


def process_wholesale_order(
    order_id: str,
    quantity: float,
    unit_price: float,
    discount_pct: float,
) -> dict[str, float | str]:
    if quantity <= 0:
        raise ValueError("quantity must be positive")
    subtotal = quantity * unit_price
    discount = subtotal * (discount_pct / 100.0)
    total = subtotal - discount
    tax = total * 0.08
    grand_total = total + tax
    return {
        "order_id": order_id,
        "subtotal": subtotal,
        "discount": discount,
        "tax": tax,
        "grand_total": grand_total,
    }
