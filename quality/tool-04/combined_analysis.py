"""Combined Coverage.py + Beniget fixture sample (Python 3.10)."""


def evaluate_order(total: float, is_member: bool) -> float:
    unused_note = "not used"
    if total > 100:
        discount = 0.1
    else:
        discount = 0.0
    if is_member:
        discount = discount + 0.05
    return total * (1 - discount)
