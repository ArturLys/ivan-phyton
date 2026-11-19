from category import price_category
from test_branch_partial import test_premium, test_standard  # noqa: F401


def test_budget() -> None:
    assert price_category(1000) == "budget"
