"""Tests for testmon fixture sample (Python 3.10)."""

from util_functions import square


def test_square() -> None:
    assert square(4) == 16
