"""Lab 5 experiments: strict/tolerant, streaming/eager, chaining, atomic output, config errors."""

import dataclasses
import json
import random
import tempfile
import time
import traceback
import tracemalloc
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from hotel_booking.importer.config import ValidationConfig, load_config
from hotel_booking.importer.exceptions import HotelImportError, RecordValidationError
from hotel_booking.importer.exporters import export_json
from hotel_booking.importer.readers import eager_rows, stream_rows
from hotel_booking.importer.services import run_import
from hotel_booking.importer.validators import validate_row

WORK = Path(tempfile.mkdtemp(prefix="lab05_"))
RULES = ValidationConfig(
    frozenset({"single", "double", "suite"}), frozenset({"free", "booked"}), 0, 99999
)


def make_csv(path: Path, valid: int, invalid: int) -> Path:
    rng = random.Random(8)
    lines = ["room_number,room_type,price,status,client"]
    bad_positions = set(rng.sample(range(valid + invalid), invalid))
    for i in range(valid + invalid):
        if i in bad_positions:
            lines.append(f"{i + 1},single,wrong,free,")
        else:
            booked = rng.random() < 0.5
            lines.append(
                f"{i + 1},{rng.choice(['single', 'double', 'suite'])},"
                f"{rng.randint(900, 7000)},{'booked' if booked else 'free'},"
                f"{'Guest' + str(i) if booked else ''}"
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def exp1_strict_vs_tolerant() -> None:
    print("== Experiment 1: strict vs tolerant (1000 valid + 10 invalid)")
    csv_path = make_csv(WORK / "rooms_1010.csv", 1000, 10)
    base = dataclasses.replace(
        load_config(Path("config.yaml")),
        input_path=csv_path,
        output_path=WORK / "out.json",
        errors_path=WORK / "err.json",
    )
    for skip in (False, True):
        config = dataclasses.replace(base, skip_invalid=skip)
        try:
            stats = run_import(config)
            result = f"OK, exported={stats.valid}, invalid={stats.invalid}"
        except RecordValidationError as error:
            result = f"stopped at {error.line - 1}-th record: {error.reason}"
        print(f"  {'tolerant' if skip else 'strict  '}: {result}")


def exp2_streaming_vs_eager() -> None:
    print("== Experiment 2: streaming vs eager import")
    print(
        f"  {'records':>8} | {'eager s':>7} | {'stream s':>8} | "
        f"{'eager peak MB':>13} | {'stream peak MB':>14}"
    )
    for n in (10_000, 100_000, 500_000):
        path = make_csv(WORK / f"rooms_{n}.csv", n, 0)
        results = []
        for func in (lambda: len(eager_rows(path)), lambda: sum(1 for _ in stream_rows(path))):
            tracemalloc.start()
            start = time.perf_counter()
            count = func()
            elapsed = time.perf_counter() - start
            peak = tracemalloc.get_traced_memory()[1] / 2**20
            tracemalloc.stop()
            assert count == n
            results.append((elapsed, peak))
        (te, me), (ts, ms) = results
        print(f"  {n:>8} | {te:>7.3f} | {ts:>8.3f} | {me:>13.2f} | {ms:>14.3f}")


def exp3_chaining() -> None:
    print("== Experiment 3: exception chaining")
    try:
        validate_row(
            2,
            {
                "room_number": "101",
                "room_type": "single",
                "price": "wrong",
                "status": "free",
                "client": "",
            },
            RULES,
        )
    except RecordValidationError as error:
        print("".join(traceback.format_exception(error, limit=1)).rstrip())
        print("  __cause__ =", repr(error.__cause__))


def exp4_atomic() -> None:
    print("== Experiment 4: atomic output")
    target = WORK / "rooms_valid.json"
    export_json(target, [{"room_number": 101, "price": 1200.0}])
    before = target.read_text(encoding="utf-8")

    def broken() -> Iterator[dict[str, Any]]:
        yield {"room_number": 102, "price": 1150.0}
        raise RuntimeError("disk error simulated during export")

    try:
        export_json(target, broken())
    except RuntimeError as error:
        print("  exception:", error)
    print(
        "  previous output intact:",
        target.read_text(encoding="utf-8") == before,
        "| .tmp exists:",
        target.with_suffix(".json.tmp").exists(),
        "| content:",
        json.loads(target.read_text(encoding="utf-8")),
    )


def exp5_config_errors() -> None:
    print("== Experiment 5: configuration errors")
    good = Path("config.yaml").read_text(encoding="utf-8")
    cases = {
        "missing config.yaml": None,
        "invalid YAML": "input: [path: data\n  bad",
        "no 'input' section": good.replace("input:\n  path: data/rooms_import.csv\n", ""),
        "min_price = -10": good.replace("min_price: 0", "min_price: -10"),
        "input file missing": good.replace("data/rooms_import.csv", "data/nope.csv"),
        "output dir missing": good.replace("output/rooms_valid.json", "new_dir/rooms.json"),
    }
    for i, (name, text) in enumerate(cases.items(), 1):
        cfg = WORK / f"config_{i}.yaml"
        if text is not None:
            cfg.write_text(
                text.replace("output/", str(WORK / "o") + "/").replace(
                    "new_dir/", str(WORK / "new_dir") + "/"
                ),
                encoding="utf-8",
            )
        try:
            stats = run_import(load_config(cfg))
            print(f"  {name:<20}: OK, valid={stats.valid} (directory created automatically)")
        except HotelImportError as error:
            kind = type(error).__name__
            print(f"  {name:<20}: {kind}: {str(error).replace(str(WORK), '<tmp>')[:80]}")


if __name__ == "__main__":
    import logging

    logging.disable(logging.CRITICAL)
    exp1_strict_vs_tolerant()
    exp2_streaming_vs_eager()
    exp3_chaining()
    exp4_atomic()
    exp5_config_errors()
