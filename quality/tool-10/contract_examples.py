"""CrossHair contract fixture sample (Python 3.10, no type hints)."""


def clamp(value, low, high):
    """
    pre: low <= high
    post: low <= __return__ <= high
    """
    if value < low:
        return low
    if value > high:
        return high
    return value


def total(values):
    """
    post: __return__ >= 0 if all(v >= 0 for v in values) else True
    """
    result = 0
    for v in values:
        result = result + v
    return result
