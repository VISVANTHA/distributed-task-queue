"""Statement/branch coverage fixture (Python 3.10)."""


def add(a: int | float, b: int | float) -> int | float:
    return a + b


def subtract(a: int | float, b: int | float) -> int | float:
    return a - b


def divide(a: int | float, b: int | float) -> float:
    if b == 0:
        raise ValueError("cannot divide by zero")
    return a / b
