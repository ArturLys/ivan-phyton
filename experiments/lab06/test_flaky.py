import random


def pick_room(free_rooms: list[int], rng: random.Random) -> int:
    return rng.choice(free_rooms)


def test_random_bad() -> None:  # flaky: depends on global randomness
    assert pick_room([101, 102], random.Random()) == 101


def test_random_deterministic() -> None:  # fixed seed -> always the same result
    assert pick_room([101, 102], random.Random(8)) == pick_room([101, 102], random.Random(8))
