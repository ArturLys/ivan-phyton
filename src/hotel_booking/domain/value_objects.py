"""Immutable value objects."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True, slots=True, order=True)
class Money:
    amount: Decimal
    currency: str = "UAH"

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise ValueError("Money amount cannot be negative")
        rounded = self.amount.quantize(Decimal("0.01"), ROUND_HALF_UP)
        object.__setattr__(self, "amount", rounded)  # frozen -> object.__setattr__

    @classmethod
    def of(cls, value: float | str | int) -> Money:
        return cls(Decimal(str(value)))

    def __add__(self, other: Money) -> Money:
        if self.currency != other.currency:
            raise ValueError("Currencies differ")
        return Money(self.amount + other.amount, self.currency)

    def __mul__(self, factor: int | Decimal) -> Money:
        return Money(self.amount * Decimal(factor), self.currency)

    def __str__(self) -> str:
        return f"{self.amount:,.2f} {self.currency}"


@dataclass(frozen=True, slots=True)
class DateRange:
    check_in: date
    check_out: date

    def __post_init__(self) -> None:
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be after check_in")

    @property
    def nights(self) -> int:
        return (self.check_out - self.check_in).days

    def overlaps(self, other: DateRange) -> bool:
        return self.check_in < other.check_out and other.check_in < self.check_out

    def __str__(self) -> str:
        return f"{self.check_in:%d.%m}-{self.check_out:%d.%m} ({self.nights} n.)"
