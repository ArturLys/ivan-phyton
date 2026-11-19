"""Decorators and closures."""

import time
from collections.abc import Callable
from functools import wraps
from typing import Any, ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")


def log_call(func: Callable[P, R]) -> Callable[P, R]:
    """Decorator: prints the call and its duration."""

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = (time.perf_counter() - start) * 1000
        print(f"[log] {func.__name__} finished in {elapsed:.3f} ms")
        return result

    return wrapper


def make_price_filter(max_price: float) -> Callable[[dict[str, Any]], bool]:
    """Closure: remembers max_price from the enclosing scope."""

    def is_affordable(room: dict[str, Any]) -> bool:
        return float(room["price"]) <= max_price

    return is_affordable
