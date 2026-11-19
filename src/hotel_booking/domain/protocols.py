"""Abstractions the service depends on (DIP, ISP)."""

from typing import Protocol, runtime_checkable

from hotel_booking.domain.models import Guest
from hotel_booking.domain.value_objects import Money


class PaymentError(Exception):
    """Payment provider declined the operation."""


@runtime_checkable
class PaymentGateway(Protocol):
    def charge(self, guest: Guest, amount: Money) -> str:
        """Charge the guest and return a transaction id."""
        ...

    def refund(self, transaction_id: str) -> None: ...


class Notifier(Protocol):
    def send(self, guest: Guest, message: str) -> None: ...


class HasId(Protocol):
    @property
    def id(self) -> int | str: ...
