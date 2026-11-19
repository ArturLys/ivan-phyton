"""Async client: checks availability of several rooms/periods in parallel.

python -m hotel_booking.availability_client --base-url http://127.0.0.1:8000
"""

import argparse
import asyncio
import time
from dataclasses import dataclass
from datetime import date, timedelta

import httpx

RETRY_STATUSES = {502, 503, 504}


@dataclass(frozen=True)
class Query:
    room_number: int
    check_in: date
    check_out: date


@dataclass(frozen=True)
class Result:
    query: Query
    available: bool | None
    attempts: int
    error: str | None = None


async def fetch_with_retry(client: httpx.AsyncClient, query: Query, retries: int = 3,
                           backoff: float = 0.2) -> Result:
    """Retry transient failures with exponential backoff: 0.2 s, 0.4 s, 0.8 s ..."""
    params = {"check_in": query.check_in.isoformat(), "check_out": query.check_out.isoformat()}
    for attempt in range(1, retries + 1):
        try:
            response = await client.get(f"/rooms/{query.room_number}/availability", params=params)
            if response.status_code in RETRY_STATUSES:
                raise httpx.HTTPStatusError("server busy", request=response.request,
                                            response=response)
            if response.status_code == 404:
                return Result(query, None, attempt, "room not found")
            response.raise_for_status()
            return Result(query, bool(response.json()["available"]), attempt)
        except (httpx.TransportError, httpx.HTTPStatusError) as error:
            if attempt == retries:
                return Result(query, None, attempt, type(error).__name__)
            await asyncio.sleep(backoff * 2 ** (attempt - 1))
    raise AssertionError("unreachable")


async def check_many(base_url: str, queries: list[Query], limit: int = 3,
                     timeout: float = 2.0, total_timeout: float = 10.0,
                     transport: httpx.AsyncBaseTransport | None = None) -> list[Result]:
    semaphore = asyncio.Semaphore(limit)  # at most `limit` requests at the same time

    async def guarded(client: httpx.AsyncClient, query: Query) -> Result:
        async with semaphore:
            return await fetch_with_retry(client, query)

    async with httpx.AsyncClient(base_url=base_url, timeout=timeout,
                                 transport=transport) as client:  # one reused client
        tasks = [asyncio.create_task(guarded(client, q)) for q in queries]
        async with asyncio.timeout(total_timeout):  # deadline for the whole batch
            return list(await asyncio.gather(*tasks))


def demo_queries() -> list[Query]:
    start = date(2026, 12, 20)
    rooms = (101, 102, 201, 202, 301, 999)
    return [Query(n, start + timedelta(days=d), start + timedelta(days=d + 3))
            for n in rooms for d in (0, 7)]


async def main_async(base_url: str, limit: int) -> None:
    queries = demo_queries()
    began = time.perf_counter()
    results = await check_many(base_url, queries, limit=limit)
    elapsed = time.perf_counter() - began
    for r in results:
        state = {True: "free", False: "BOOKED", None: f"error: {r.error}"}[r.available]
        print(f"room {r.query.room_number} {r.query.check_in}..{r.query.check_out}: "
              f"{state} (attempts={r.attempts})")
    print(f"{len(queries)} checks, semaphore={limit}, elapsed {elapsed:.3f} s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--limit", type=int, default=3)
    args = parser.parse_args()
    asyncio.run(main_async(args.base_url, args.limit))
