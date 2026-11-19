"""Concrete implementations of the protocols (no inheritance needed)."""

from itertools import count

from hotel_booking.domain.models import Guest
from hotel_booking.domain.protocols import PaymentError
from hotel_booking.domain.value_objects import Money

DEFAULT_LIMIT = Money.of(50_000)


class DemoPaymentGateway:
    def __init__(self, limit: Money = DEFAULT_LIMIT) -> None:
        self._ids = count(1)
        self.limit = limit
        self.refunded: list[str] = []

    def charge(self, guest: Guest, amount: Money) -> str:
        if amount > self.limit:
            raise PaymentError(f"Amount {amount} exceeds card limit")
        return f"PAY-{next(self._ids):04d}"

    def refund(self, transaction_id: str) -> None:
        self.refunded.append(transaction_id)


class ConsoleNotifier:
    def send(self, guest: Guest, message: str) -> None:
        print(f"  [email to {guest.email}] {message}")
