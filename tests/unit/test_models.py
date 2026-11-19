import pytest

from hotel_booking.domain.models import Guest, Hotel, StandardRoom, Suite
from hotel_booking.domain.value_objects import DateRange, Money


@pytest.mark.parametrize(
    ("room", "expected"),
    [
        (StandardRoom(101, Money.of(1200)), 3600),
        (Suite(301, Money.of(4200), service_fee=Money.of(600)), 14400),
    ],
    ids=["standard", "suite-with-fee"],
)
def test_price_for_stay_is_polymorphic(room: StandardRoom | Suite, stay: DateRange,
                                       expected: float) -> None:
    assert float(room.price_for(stay).amount) == pytest.approx(expected)


@pytest.mark.parametrize("number", [0, -101])
def test_room_number_must_be_positive(number: int) -> None:
    with pytest.raises(ValueError, match="positive"):
        StandardRoom(number, Money.of(1000))


def test_zero_price_is_rejected_by_property_setter() -> None:
    room = StandardRoom(101, Money.of(1000))
    with pytest.raises(ValueError):
        room.base_price = Money.of(0)
    room.base_price = Money.of("0.01")  # boundary: smallest valid price
    assert room.base_price == Money.of("0.01")


def test_guest_requires_name_and_email() -> None:
    with pytest.raises(ValueError, match="Invalid guest"):
        Guest(" ", "no-at-sign")


def test_hotel_dunder_methods() -> None:
    hotel = Hotel("H", [Suite(301, Money.of(1), Money.of(1)), StandardRoom(101, Money.of(1))])
    assert len(hotel) == 2
    assert 101 in hotel and 999 not in hotel
    assert [r.number for r in hotel] == [101, 301]
    assert repr(hotel) == "Hotel('H', rooms=2)"
