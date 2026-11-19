def price_category(price: float) -> str:
    if price >= 3000:
        return "premium"
    if price >= 1500:
        return "standard"
    return "budget"
