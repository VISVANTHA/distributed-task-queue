"""Partial tests for coverage fixture (Python 3.10)."""

from calculator import add, subtract, divide


def test_add() -> None:
    assert add(2, 3) == 5


def test_subtract() -> None:
    assert subtract(5, 2) == 3


def test_divide_ok() -> None:
    assert divide(10, 2) == 5.0
