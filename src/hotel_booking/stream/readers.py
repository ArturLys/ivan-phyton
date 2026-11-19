"""Source stage: streaming reading of CSV files."""

from collections.abc import Iterator
from itertools import chain
from pathlib import Path


def read_lines(path: Path) -> Iterator[str]:
    """Read a file line by line; the file is open only while the generator runs."""
    with path.open(encoding="utf-8") as file:
        next(file, None)  # skip header
        for line in file:
            yield line


def clean_lines(lines: Iterator[str]) -> Iterator[str]:
    """Strip whitespace and drop empty lines."""
    for line in lines:
        line = line.strip()
        if line:
            yield line


def read_many(paths: list[Path]) -> Iterator[str]:
    """itertools.chain: several files as one continuous stream."""
    return chain.from_iterable(read_lines(path) for path in paths)
