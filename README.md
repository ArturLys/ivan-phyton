# Hotel Booking System

REST API and command-line tools for a small hotel: rooms, guests and reservations.
Course project for "Professional Python", variant 8.

## Description

A hotel keeps rooms (number, type, price per night, status), guests and reservations.
The system lists free rooms for a period, books and cancels rooms, finds the cheapest
free room, calculates potential and actual revenue and never allows a room to be
booked twice for overlapping dates (checked in the service and by a database trigger).

## Features

- Rooms, guests and reservations stored in SQLite through SQLAlchemy 2.0 (Alembic migrations)
- Free rooms for a period, cheapest free room, potential / actual revenue
- Date-conflict check: double booking returns `409 Conflict`
- FastAPI REST API with Pydantic validation, Swagger UI (`/docs`), ReDoc, `/health`
- Asynchronous availability checks (asyncio, HTTPX, Semaphore, retry with backoff)
- CSV/JSON/YAML importer with logging, profiling and NumPy/cached analytics
- Configuration only through environment variables (`pydantic-settings`), no secrets in Git
- Wheel / sdist packaging, multi-stage Docker image (non-root, HEALTHCHECK), Docker Compose
- GitHub Actions: ruff, format check, mypy --strict, pytest + coverage >= 80 %,
  Python 3.11/3.12 matrix, package build + clean install, Docker build + smoke test

## Requirements

- Python 3.11 or 3.12
- Docker 24+ (optional, for the container)
- Git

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
| 10 | `config.py`, `cli.py`, `Dockerfile`, `.github/workflows/ci.yml` | packaging, Docker, CI |

## Installation

    python -m venv .venv
    .venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
    python -m pip install -e ".[test,dev]"

## Configuration

All settings come from environment variables or a local `.env` file:

    cp .env.example .env        # Windows: copy .env.example .env

| Variable | Default | Meaning |
|----------|---------|---------|
| `APP_ENV` (or `ENVIRONMENT`) | `development` | `development`, `test` or `production` |
| `DATABASE_URL` | `sqlite:///hotel.db` | SQLAlchemy database URL |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `HOST`, `PORT` | `127.0.0.1`, `8000` | address of `hotel-booking serve` |
| `APP_NAME` | `Hotel Booking` | title shown in Swagger UI |
| `PAYMENT_API_KEY` | - | secret: only in the environment / GitHub Secrets |

`development` enables auto-reload; `production` disables it. Changing a variable
(`$env:LOG_LEVEL="DEBUG"` in PowerShell, `export LOG_LEVEL=DEBUG` in bash) changes the
behaviour without touching the code. `hotel-booking config` prints the effective values
with the secret masked.

### Secrets

`.env` is in `.gitignore` and `.dockerignore`; `.env.example` contains only empty
placeholders. No passwords, tokens or keys are stored in the code, the README, the
Dockerfile or Git history; `PAYMENT_API_KEY` is a `SecretStr` and is never logged.
In CI it comes from `${{ secrets.PAYMENT_API_KEY }}`.

## Running locally

    hotel-booking init-db --demo          # create tables (+5 demo rooms) in DATABASE_URL
    hotel-booking rooms --type double     # list rooms from the database
    hotel-booking serve                   # REST API on HOST:PORT
    # or: alembic upgrade head && uvicorn hotel_booking.api:app --reload

Swagger UI: http://127.0.0.1:8000/docs, ReDoc: `/redoc`, schema: `/openapi.json`,
health: `/health`. Other tools: `hotel-booking menu` (Lab 1 console menu),
`hotel-booking-import --config config.yaml` (Lab 5 importer).

## Running with Docker

    docker build -t hotel-booking:1.0.0 .
    docker run -d --name hotel -p 8000:8000 -e LOG_LEVEL=INFO -v hotel-data:/app/data hotel-booking:1.0.0
    curl http://127.0.0.1:8000/health

The SQLite database lives in the `hotel-data` volume, so data survives container restarts.
The image is multi-stage, runs as a non-root user and has a `HEALTHCHECK`.
Alembic migrations run automatically when the container starts. With Compose:

    docker compose up --build

## API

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

## Testing

    ruff check . && ruff format --check .
    mypy src
    pytest --cov=hotel_booking --cov-branch

## Build

    python -m build        # dist/hotel_booking-1.0.0-py3-none-any.whl and .tar.gz
    python -m venv test_env && test_env\Scripts\pip install dist\hotel_booking-1.0.0-py3-none-any.whl
    test_env\Scripts\hotel-booking --version

## Project structure

    hotel_booking/
    ├── .github/workflows/ci.yml   CI pipeline
    ├── src/hotel_booking/
    │   ├── api.py                 FastAPI application (REST API, /health)
    │   ├── cli.py                 production CLI (`hotel-booking`)
    │   ├── config.py              Settings from environment variables
    │   ├── logging_setup.py       production logging
    │   ├── schemas.py             Pydantic request/response models
    │   ├── db/                    SQLAlchemy models, repositories, service layer
    │   ├── domain/                OOP domain model (Lab 4)
    │   ├── importer/              CSV/JSON/YAML importer (Lab 5)
    │   ├── perf/                  optimised analytics (Lab 9)
    │   └── analysis/, stream/     Labs 2-3
    ├── tests/                     unit/ and integration/ tests (pytest)
    ├── migrations/                Alembic migrations
    ├── benchmarks/                Lab 9 benchmarks
    ├── Dockerfile, .dockerignore, docker-compose.yml
    ├── .env.example, .gitignore
    ├── pyproject.toml, alembic.ini, LICENSE
    └── README.md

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

## Authors

Germanovych I. I., group FEP-31s, Ivan Franko National University of Lviv.

## License

MIT, see `LICENSE`.
