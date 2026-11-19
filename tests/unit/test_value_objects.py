from datetime import date
from decimal import Decimal

import pytest

from hotel_booking.domain.value_objects import DateRange, Money


def test_money_is_rounded_to_two_digits() -> None:
    assert Money.of("10.005").amount == Decimal("10.01")


def test_negative_money_raises_value_error() -> None:
    with pytest.raises(ValueError, match="cannot be negative"):
        Money.of(-1)


def test_money_add_and_multiply() -> None:
    assert (Money.of(1200) + Money.of(600)) * 3 == Money.of(5400)


def test_adding_different_currencies_is_forbidden() -> None:
    with pytest.raises(ValueError):
        Money.of(1) + Money(Decimal(1), "EUR")


def test_money_is_immutable() -> None:
    money = Money.of(5)
    with pytest.raises(AttributeError):
        money.amount = Decimal(10)  # type: ignore[misc]


def test_date_range_nights() -> None:
    assert DateRange(date(2026, 12, 30), date(2027, 1, 2)).nights == 3


@pytest.mark.parametrize("check_out", [date(2026, 12, 20), date(2026, 12, 19)],
                         ids=["same-day", "before-check-in"])
def test_invalid_date_range_raises(check_out: date) -> None:
    with pytest.raises(ValueError, match="after check_in"):
        DateRange(date(2026, 12, 20), check_out)


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (date(2026, 12, 21), date(2026, 12, 22), True),   # inside
        (date(2026, 12, 18), date(2026, 12, 21), True),   # crosses check-in
        (date(2026, 12, 23), date(2026, 12, 25), False),  # boundary: starts on check-out day
        (date(2026, 12, 18), date(2026, 12, 20), False),  # boundary: ends on check-in day
    ],
    ids=["inside", "cross", "touch-end", "touch-start"],
)
def test_overlaps(stay: DateRange, start: date, end: date, expected: bool) -> None:
    assert stay.overlaps(DateRange(start, end)) is expected
