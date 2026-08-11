"""Cognitive complexity fixture sample (Python 3.10)."""


def classify_transaction(
    amount: float,
    is_international: bool,
    is_new_customer: bool,
    flagged: bool,
) -> str:
    if amount > 10000:
        if is_international:
            if is_new_customer:
                if flagged:
                    return "high_risk_review"
                return "international_new_customer"
            return "international_review"
        if flagged:
            return "domestic_flagged"
        return "domestic_review"
    if is_new_customer and flagged:
        return "small_flagged"
    return "approved"
