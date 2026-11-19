"""Generation of a large test CSV (about 2 % invalid rows)."""

import random
from itertools import count, islice
from pathlib import Path

PRICES = {"single": (900, 1600), "double": (1500, 2600), "suite": (3500, 7000)}
NAMES = ("Olena", "Taras", "Iryna", "Andrii", "Maria", "Petro", "Oksana", "Bohdan")


def generate_csv(path: Path, n: int, seed: int = 8) -> Path:
    rng = random.Random(seed)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        file.write("room_number,type,price,status,client\n")
        for number in islice(count(1), n):  # count() is infinite -> islice limits it
            room_type = rng.choice(tuple(PRICES))
            price = round(rng.uniform(*PRICES[room_type]), 2)
            booked = rng.random() < 0.6
            client = rng.choice(NAMES) if booked else ""
            line = f"{number},{room_type},{price},{'booked' if booked else 'free'},{client}"
            bad = rng.random()
            if bad < 0.005:
                line = f"{number},{room_type},-{price},free,"
            elif bad < 0.010:
                line = f"{number},penthouse,{price},free,"
            elif bad < 0.015:
                line = f"{number},{room_type},abc,free,"
            elif bad < 0.020:
                line = f"{number},{room_type},{price},booked,"
            elif bad < 0.025:
                line = "   "
            file.write(line + "\n")
    return path
