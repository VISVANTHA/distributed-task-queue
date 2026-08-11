"""MC/DC fixture sample (Python 3.10)."""


def classify_score(score: int, is_bonus: bool, is_premium: bool) -> str:
    if score >= 75 and (is_bonus or is_premium):
        return "pass_with_credit"
    return "standard"
