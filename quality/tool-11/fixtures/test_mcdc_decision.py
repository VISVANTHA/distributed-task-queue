"""Tests for pymcdc fixture sample (Python 3.10)."""

from mcdc_decision import classify_score


def test_pass_with_credit_bonus() -> None:
    assert classify_score(80, True, False) == "pass_with_credit"


def test_standard() -> None:
    assert classify_score(70, False, False) == "standard"
