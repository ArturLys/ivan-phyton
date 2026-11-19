from category import price_category


def test_premium() -> None:
    assert price_category(5000) == "premium"


def test_standard() -> None:
    assert price_category(2000) == "standard"
