"""Tests for cosmic-ray fixture sample (Python 3.10)."""

from calculator import add, is_even


def test_add() -> None:
    assert add(2, 3) == 5


def test_is_even() -> None:
    assert is_even(4) is True
    assert is_even(3) is False
