"""Lab 9 benchmark: python benchmarks/benchmark.py  (results -> benchmarks/results.json, *.png)."""

import json
import os
import statistics
import time
from collections.abc import Callable
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from hotel_booking.perf.analytics import (  # noqa: E402
    Report,
    conflicts_naive,
    conflicts_sweep,
    group_by_room,
    report_baseline,
    report_numpy,
)
from hotel_booking.perf.caching import AvailabilityIndex  # noqa: E402
from hotel_booking.perf.data import generate  # noqa: E402
from hotel_booking.perf.parallel import (  # noqa: E402
    load_sequential,
    load_threaded,
    report_processes,
    report_threads,
    run_counter,
)
from hotel_booking.perf.profiling import measure, peak_memory_mb, profile  # noqa: E402

OUT = Path(__file__).parent
SIZES = (10_000, 100_000, 500_000)
PER_ROOM = 100
COLORS = {"Baseline": "#2a78d6", "Threads": "#eb6834", "Processes": "#1baf7a", "NumPy": "#eda100"}


def methods(workers: int = 4) -> dict[str, Callable[..., Report]]:
    return {
        "Baseline": report_baseline,
        "Threads": lambda b: report_threads(b, workers),
        "Processes": lambda b: report_processes(b, workers),
        "NumPy": report_numpy,
    }


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main() -> None:
    results: dict[str, object] = {"cpu_count": os.cpu_count()}
    print(f"CPU logical cores: {os.cpu_count()}, bookings per room: {PER_ROOM}")

    section("cProfile: baseline report, 100 000 bookings")
    data = generate(100_000, PER_ROOM)
    _, text = profile(lambda: report_baseline(data), top=8)
    print("\n".join(line for line in text.splitlines()[0:20] if line.strip()))

    section("tracemalloc: peak memory, 100 000 bookings")
    memory = {name: peak_memory_mb(lambda f=f: f(data)) for name, f in methods().items()}
    for name, mb in memory.items():
        print(f"{name:<10} {mb:8.2f} MB")
    results["memory_mb"] = memory

    section("Benchmark: 5 repeats, 4 workers")
    table = []
    print(f"{'size':>8} | {'method':<10} | runs, s{'':<34} | {'mean, s':>8} | speedup")
    for size in SIZES:
        bookings = generate(size, PER_ROOM)
        reference = None
        base_mean = 0.0
        for name, func in methods().items():
            result, times = measure(lambda: func(bookings), repeats=5)
            if reference is None:
                reference = result
            assert result == reference, f"{name} returned a different report"
            mean = statistics.mean(times)
            base_mean = base_mean or mean
            row = {
                "size": size,
                "method": name,
                "runs": times,
                "mean": mean,
                "speedup": base_mean / mean,
            }
            table.append(row)
            runs = " ".join(f"{t:6.3f}" for t in times)
            print(f"{size:>8} | {name:<10} | {runs:<40} | {mean:8.3f} | {base_mean / mean:6.2f}x")
        print(f"{'':>8}   correctness: all methods -> {reference}")
    results["benchmark"] = table

    section("Workers: 500 000 bookings, 3 repeats")
    big = generate(500_000, PER_ROOM)
    workers_rows = []
    print(f"{'workers':>7} | {'threads, s':>10} | {'processes, s':>12}")
    for workers in (1, 2, 4, 8):
        _, tt = measure(lambda: report_threads(big, workers), repeats=3)
        _, tp = measure(lambda: report_processes(big, workers), repeats=3)
        workers_rows.append(
            {"workers": workers, "threads": statistics.mean(tt), "processes": statistics.mean(tp)}
        )
        print(f"{workers:>7} | {statistics.mean(tt):10.3f} | {statistics.mean(tp):12.3f}")
    results["workers"] = workers_rows

    section("Algorithm: naive O(k^2) vs sort + bisect O(k log k), 100 000 bookings")
    groups = list(group_by_room(data).values())
    naive, tn = measure(lambda: sum(conflicts_naive(g) for g in groups), repeats=3)
    sweep, ts = measure(lambda: sum(conflicts_sweep(g) for g in groups), repeats=3)
    assert naive == sweep
    print(
        f"naive {statistics.mean(tn):.3f} s, sweep {statistics.mean(ts):.3f} s, "
        f"speedup {statistics.mean(tn) / statistics.mean(ts):.1f}x, conflicts={sweep}"
    )
    results["sweep"] = {"naive": statistics.mean(tn), "sweep": statistics.mean(ts)}

    section("I/O-bound: loading 8 channel-manager sources (150 ms latency each)")
    t = time.perf_counter()
    n_seq = load_sequential(8)
    t_seq = time.perf_counter() - t
    t = time.perf_counter()
    n_thr = load_threaded(8)
    t_thr = time.perf_counter() - t
    assert n_seq == n_thr
    print(
        f"sequential {t_seq:.3f} s | ThreadPoolExecutor(8) {t_thr:.3f} s | "
        f"speedup {t_seq / t_thr:.1f}x | records {n_thr}"
    )
    results["io"] = {"sequential": t_seq, "threads": t_thr}

    section("Race condition: 8 threads x 500 updates of a shared counter")
    for use_lock in (False, True):
        values = [run_counter(use_lock) for _ in range(3)]
        print(f"{'with Lock   ' if use_lock else 'without Lock'}: {values} (expected 4000)")

    section("Caching: 1 000 identical availability queries, 2 000 rooms")
    index = AvailabilityIndex(list(range(2000)))
    for r, s, e in zip(data.room[:20000], data.start[:20000], data.end[:20000], strict=True):
        index.bookings.setdefault(r % 2000, []).append((s, e))
    index.invalidate()
    t = time.perf_counter()
    plain = [index.free_rooms_uncached(100, 103) for _ in range(1000)]
    t_plain = time.perf_counter() - t
    t = time.perf_counter()
    cached = [index.free_rooms(100, 103) for _ in range(1000)]
    t_cache = time.perf_counter() - t
    assert plain == cached
    print(
        f"no cache {t_plain:.3f} s | lru_cache {t_cache:.4f} s | speedup "
        f"{t_plain / t_cache:.0f}x | {index.cache_info()}"
    )
    room = cached[0][0]
    index.book(room, 100, 103)
    print(
        f"after booking room {room}: {index.cache_info()} -> cache invalidated, "
        f"room {room} free: {room in index.free_rooms(100, 103)}"
    )
    results["cache"] = {"plain": t_plain, "cached": t_cache}

    (OUT / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    charts(table, workers_rows)


def charts(table: list[dict[str, object]], workers_rows: list[dict[str, float]]) -> None:
    plt.rcParams.update(
        {
            "font.family": "Times New Roman",
            "font.size": 11,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=200)
    for name, color in COLORS.items():
        rows = [r for r in table if r["method"] == name]
        xs = [r["size"] for r in rows]
        ys = [r["mean"] for r in rows]
        ax.plot(xs, ys, marker="o", markersize=5, linewidth=2, color=color, label=name)
    ax.set(xscale="log", yscale="log", xlabel="Кількість бронювань", ylabel="Середній час, с")
    ax.grid(True, which="major", color="#dddddd", linewidth=0.6)
    ax.legend(frameon=False, loc="lower right", ncols=2)
    fig.tight_layout()
    fig.savefig(OUT / "time_vs_size.png")

    fig, ax = plt.subplots(figsize=(6.4, 3.2), dpi=200)
    xs = [r["workers"] for r in workers_rows]
    base = workers_rows[0]["threads"]
    for key, label, color in (
        ("threads", "Threads", COLORS["Threads"]),
        ("processes", "Processes", COLORS["Processes"]),
    ):
        ys = [base / r[key] for r in workers_rows]
        ax.plot(xs, ys, marker="o", markersize=5, linewidth=2, color=color, label=label)
        ax.annotate(
            f"{ys[-1]:.2f}x",
            (xs[-1], ys[-1]),
            xytext=(6, 0),
            textcoords="offset points",
            va="center",
            fontsize=10,
        )
    ax.axhline(1, color="#999999", linewidth=0.8, linestyle="--")
    ax.set(xlabel="Кількість workers", ylabel="Speedup відносно 1 потоку", xticks=xs)
    ax.grid(True, axis="y", color="#dddddd", linewidth=0.6)
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "speedup_workers.png")


if __name__ == "__main__":
    import sys

    if "--charts-only" in sys.argv:  # redraw from saved results without re-measuring
        saved = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
        charts(saved["benchmark"], saved["workers"])
    else:
        main()
