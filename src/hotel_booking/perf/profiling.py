"""cProfile and tracemalloc helpers."""

import cProfile
import io
import pstats
import time
import tracemalloc
from collections.abc import Callable
from typing import TypeVar

R = TypeVar("R")


def profile(func: Callable[[], R], top: int = 10) -> tuple[R, str]:
    profiler = cProfile.Profile()
    result = profiler.runcall(func)
    stream = io.StringIO()
    stats = pstats.Stats(profiler, stream=stream).strip_dirs().sort_stats("cumulative")
    stats.print_stats(top)
    return result, stream.getvalue()


def measure(func: Callable[[], R], repeats: int = 5) -> tuple[R, list[float]]:
    times = []
    result = func()  # warm-up run, also used for the correctness check
    for _ in range(repeats):
        start = time.perf_counter()
        func()
        times.append(time.perf_counter() - start)
    return result, times


def peak_memory_mb(func: Callable[[], object]) -> float:
    tracemalloc.start()
    func()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return peak / 2**20
