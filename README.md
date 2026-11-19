# Hotel Booking System

Course project for "Professional Python", variant 8 (Germanovych I. I., group FEP-31s).

A hotel keeps rooms (number, type, price per night, status), guests and reservations.
The system lists free rooms for a period, books and cancels rooms, finds the cheapest
free room, calculates potential and actual revenue and never allows a room to be
booked twice for overlapping dates (checked in the service and by a database trigger).

The project grew through 10 labs (git tags `lab01` ... `lab10`):

| Lab | Package / files | Topic |
|-----|-----------------|-------|
| 1 | `models.py`, `services.py`, `main.py` | src-layout, console app, Git |
| 2 | `analysis/` | collections, comprehensions, closures, decorators |
| 3 | `stream/` | iterators, generators, lazy pipeline |
| 4 | `domain/` | OOP, ABC, Protocol, generics, mypy |
| 5 | `importer/`, `config.yaml` | exceptions, CSV/JSON/YAML, logging, atomic write |
| 6 | `tests/` | pytest, fixtures, mocks, coverage |
| 7 | `db/`, `migrations/` | SQLite, SQLAlchemy, repositories, Alembic |
| 8 | `api.py`, `schemas.py`, `availability_client.py` | FastAPI, asyncio, HTTPX |
| 9 | `perf/`, `benchmarks/` | profiling, threads, processes, NumPy, caching |
| 10 | `config.py`, `Dockerfile`, `.github/workflows/ci.yml` | packaging, Docker, CI |

## Installation

    python -m venv .venv
    .venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
    python -m pip install -e ".[test,dev]"

## Configuration

All settings come from environment variables (or a local `.env`, see `.env.example`):

| Variable | Default | Meaning |
|----------|---------|---------|
| `APP_ENV` | `development` | `development`, `test` or `production` |
| `DATABASE_URL` | `sqlite:///hotel.db` | SQLAlchemy database URL |
| `LOG_LEVEL` | `INFO` | `DEBUG` ... `ERROR` |
| `PAYMENT_API_KEY` | - | secret, set only in the environment / GitHub Secrets |

`.env` is in `.gitignore`; no passwords or keys are stored in the code or the image.

## Local run

    alembic upgrade head
    uvicorn hotel_booking.api:app --reload     # or: hotel-booking-api
    # Swagger UI: http://127.0.0.1:8000/docs, health: http://127.0.0.1:8000/health

Console tools: `hotel-booking` (Lab 1 menu), `hotel-booking-import --config config.yaml`.

## Docker

    docker build -t hotel-booking:1.0.0 .
    docker run -d --name hotel -p 8000:8000 -e LOG_LEVEL=INFO -v hotel-data:/app/data hotel-booking:1.0.0
    curl http://127.0.0.1:8000/health

The SQLite database lives in the `hotel-data` volume, so data survives container restarts.
The image is multi-stage, runs as a non-root user and has a `HEALTHCHECK`.

## REST API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | service and database status |
| GET | `/rooms?room_type=&max_price=` | list of rooms |
| POST | `/rooms` | add a room |
| PATCH | `/rooms/{number}` | change the price |
| GET | `/rooms/available?check_in=&check_out=&room_type=&max_price=` | free rooms |
| GET | `/rooms/cheapest?check_in=&check_out=` | cheapest free room |
| GET | `/rooms/revenue?nights=` | potential and actual revenue |
| GET | `/rooms/{number}/availability?check_in=&check_out=` | one room |
| POST | `/guests` | register a guest |
| POST | `/reservations` | book (409 on conflict) |
| GET | `/reservations/{id}` | reservation details |
| DELETE | `/reservations/{id}` | cancel (204) |
| GET | `/stats/summary` | summary computed with asyncio.gather |

## Tests and quality

    ruff check . && ruff format --check .
    mypy src
    pytest --cov=hotel_booking --cov-branch

## Build

    python -m build        # dist/hotel_booking-1.0.0-py3-none-any.whl and .tar.gz

## CI/CD

`.github/workflows/ci.yml` runs on every push and pull request: ruff (lint + format),
mypy, pytest with coverage (Python 3.11 and 3.12), package build with installation of the
wheel into a clean environment, Docker build and a `/health` smoke test.

## Demo scenario

1. `docker run ...` and open `/docs`.
2. `POST /rooms` (101 single 1200, 301 suite 4200), `POST /guests`.
3. `POST /reservations` for room 301, 20-23 Dec -> 201; the same room 21-22 Dec -> 409.
4. `GET /rooms/available`, `/rooms/cheapest`, `/rooms/revenue?nights=3`.
5. `DELETE /reservations/1` -> 204, the room is free again.
