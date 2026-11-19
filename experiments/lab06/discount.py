def apply_discount(price: float, percent: float) -> float:
    """Intentional defect: subtracts percent as an absolute value."""
    return price - percent
