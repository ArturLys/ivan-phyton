"""Lab 4: DI vs hard-coded dependency; inheritance vs composition."""

from abc import ABC, abstractmethod
from unittest.mock import Mock

from hotel_booking.domain.adapters import DemoPaymentGateway
from hotel_booking.domain.models import Guest
from hotel_booking.domain.protocols import PaymentGateway
from hotel_booking.domain.value_objects import Money


# ---- Variant A: the service creates a concrete dependency itself
class CheckoutServiceA:
    def __init__(self) -> None:
        self.gateway = DemoPaymentGateway()  # hard-coded, cannot be replaced

    def pay(self, guest: Guest, amount: Money) -> str:
        return self.gateway.charge(guest, amount)


# ---- Variant B: dependency injection through an abstraction (DIP)
class CheckoutServiceB:
    def __init__(self, gateway: PaymentGateway) -> None:
        self.gateway = gateway

    def pay(self, guest: Guest, amount: Money) -> str:
        return self.gateway.charge(guest, amount)


# ---- Inheritance: behaviour is fixed in the subclass
class BaseReport(ABC):
    def build(self, rows: list[tuple[int, float]]) -> str:
        return self.format([r for r in rows if r[1] > 0])

    @abstractmethod
    def format(self, rows: list[tuple[int, float]]) -> str: ...


class CsvReport(BaseReport):
    def format(self, rows: list[tuple[int, float]]) -> str:
        return "\n".join(f"{n},{p}" for n, p in rows)


# ---- Composition: report HAS a validator and a formatter (replaceable parts)
class PositivePrice:
    def __call__(self, row: tuple[int, float]) -> bool:
        return row[1] > 0


class CsvFormatter:
    def __call__(self, rows: list[tuple[int, float]]) -> str:
        return "\n".join(f"{n},{p}" for n, p in rows)


class MarkdownFormatter:
    def __call__(self, rows: list[tuple[int, float]]) -> str:
        return "\n".join(f"| {n} | {p} |" for n, p in rows)


class Report:
    def __init__(
        self, validator: PositivePrice, formatter: CsvFormatter | MarkdownFormatter
    ) -> None:
        self.validator, self.formatter = validator, formatter

    def build(self, rows: list[tuple[int, float]]) -> str:
        return self.formatter([r for r in rows if self.validator(r)])


if __name__ == "__main__":
    guest = Guest("Olena", "olena@example.com")
    print("A:", CheckoutServiceA().pay(guest, Money.of(1200)), "(real gateway only)")
    fake = Mock(spec=PaymentGateway)
    fake.charge.return_value = "TEST-1"
    print("B:", CheckoutServiceB(fake).pay(guest, Money.of(1200)), "(mock injected)")
    fake.charge.assert_called_once()
    rows = [(101, 1200.0), (102, -1.0), (301, 4200.0)]
    print("Inheritance CSV:", CsvReport().build(rows).replace("\n", " ; "))
    print(
        "Composition CSV:", Report(PositivePrice(), CsvFormatter()).build(rows).replace("\n", " ; ")
    )
    print(
        "Composition MD :",
        Report(PositivePrice(), MarkdownFormatter()).build(rows).replace("\n", " ; "),
    )
