import pytest
from discount import apply_discount


def test_discount_weak() -> None:
    apply_discount(1000, 10)  # executes the code but verifies nothing


def test_discount_strong() -> None:
    assert apply_discount(1000, 10) == pytest.approx(900)
