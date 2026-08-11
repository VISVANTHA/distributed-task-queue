"""Partial tests for coverage-py-beniget fixture (Python 3.10)."""

from combined_analysis import evaluate_order


def test_member_discount() -> None:
    assert evaluate_order(150, True) == 150 * 0.85


def test_non_member() -> None:
    assert evaluate_order(50, False) == 50
