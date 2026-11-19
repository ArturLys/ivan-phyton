"""FastAPI application: REST API over the service and repository layers."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date, timedelta
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status

from hotel_booking import __version__
from hotel_booking.db.database import Base, make_engine, make_session_factory
from hotel_booking.db.service import (
    BookingConflictError,
    BookingRequest,
    HotelDbService,
    NotFoundError,
)
from hotel_booking.schemas import (
    AvailabilityOut,
    GuestCreate,
    GuestOut,
    ReservationCreate,
    ReservationOut,
    RevenueOut,
    RoomCreate,
    RoomOut,
    RoomType,
    RoomUpdate,
    Stay,
    SummaryOut,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = make_engine()
    Base.metadata.create_all(engine)  # no-op if alembic already created the schema
    app.state.service = HotelDbService(make_session_factory(engine))
    yield
    engine.dispose()


app = FastAPI(title="Hotel Booking API", version=__version__, lifespan=lifespan,
              description="Variant 8: rooms, guests and reservations.")


def get_service(request: Request) -> HotelDbService:
    service: HotelDbService = request.app.state.service
    return service


ServiceDep = Annotated[HotelDbService, Depends(get_service)]


def stay_query(check_in: date, check_out: date) -> Stay:
    """Query parameters ?check_in=...&check_out=... validated by the Stay schema."""
    try:
        return Stay(check_in=check_in, check_out=check_out)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


StayDep = Annotated[Stay, Depends(stay_query)]


@app.get("/rooms", response_model=list[RoomOut], tags=["rooms"])
def list_rooms(service: ServiceDep, room_type: RoomType | None = None,
               max_price: Annotated[float | None, Query(gt=0)] = None) -> list[RoomOut]:
    return [RoomOut.model_validate(r) for r in service.list_rooms(room_type, max_price)]


@app.post("/rooms", response_model=RoomOut, status_code=status.HTTP_201_CREATED, tags=["rooms"])
def create_room(body: RoomCreate, service: ServiceDep) -> RoomOut:
    if any(r.number == body.number for r in service.list_rooms()):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Room {body.number} already exists")
    return RoomOut.model_validate(service.add_room(body.number, body.room_type, body.price))


@app.get("/rooms/available", response_model=list[RoomOut], tags=["rooms"])
def available_rooms(service: ServiceDep, stay: StayDep, room_type: RoomType | None = None,
                    max_price: Annotated[float | None, Query(gt=0)] = None) -> list[RoomOut]:
    rooms = service.available(stay.check_in, stay.check_out, room_type, max_price)
    return [RoomOut.model_validate(r) for r in rooms]


@app.get("/rooms/cheapest", response_model=RoomOut, tags=["rooms"])
def cheapest_room(service: ServiceDep, stay: StayDep) -> RoomOut:
    room = service.cheapest(stay.check_in, stay.check_out)
    if room is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No free rooms for these dates")
    return RoomOut.model_validate(room)


@app.get("/rooms/revenue", response_model=RevenueOut, tags=["rooms"])
def revenue(service: ServiceDep, nights: Annotated[int, Query(ge=1, le=365)] = 1) -> RevenueOut:
    return RevenueOut(nights=nights, potential=service.potential_revenue(nights),
                      actual=service.revenue())


@app.patch("/rooms/{number}", response_model=RoomOut, tags=["rooms"])
def update_room_price(number: int, body: RoomUpdate, service: ServiceDep) -> RoomOut:
    try:
        return RoomOut.model_validate(service.update_price(number, body.price))
    except NotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error


@app.get("/rooms/{number}/availability", response_model=AvailabilityOut, tags=["rooms"])
async def room_availability(number: int, service: ServiceDep, stay: StayDep) -> AvailabilityOut:
    try:  # blocking DB call is moved to a worker thread, the event loop stays free
        free = await asyncio.to_thread(service.is_available, number, stay.check_in, stay.check_out)
    except NotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    return AvailabilityOut(room_number=number, check_in=stay.check_in,
                           check_out=stay.check_out, available=free)


@app.post("/guests", response_model=GuestOut, status_code=status.HTTP_201_CREATED,
          tags=["guests"])
def register_guest(body: GuestCreate, service: ServiceDep) -> GuestOut:
    try:
        guest_id = service.register_guest(body.name, str(body.email), body.phone)
    except BookingConflictError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    return GuestOut(id=guest_id, **body.model_dump())


@app.post("/reservations", response_model=ReservationOut, status_code=status.HTTP_201_CREATED,
          tags=["reservations"])
def create_reservation(body: ReservationCreate, service: ServiceDep) -> ReservationOut:
    request = BookingRequest(body.room_number, str(body.guest_email), body.check_in, body.check_out)
    try:
        reservation_id = service.book(request)
    except NotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except BookingConflictError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    return ReservationOut.model_validate(service.get_reservation(reservation_id))


@app.get("/reservations/{reservation_id}", response_model=ReservationOut, tags=["reservations"])
def get_reservation(reservation_id: int, service: ServiceDep) -> ReservationOut:
    try:
        return ReservationOut.model_validate(service.get_reservation(reservation_id))
    except NotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error


@app.delete("/reservations/{reservation_id}", status_code=status.HTTP_204_NO_CONTENT,
            tags=["reservations"])
def cancel_reservation(reservation_id: int, service: ServiceDep) -> Response:
    try:
        service.cancel(reservation_id)
    except NotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/stats/summary", response_model=SummaryOut, tags=["stats"])
async def summary(service: ServiceDep) -> SummaryOut:
    """Three independent queries run concurrently: create_task + gather."""
    today = date.today()
    tomorrow = today + timedelta(days=1)
    rooms_task = asyncio.create_task(asyncio.to_thread(service.list_rooms))
    free_task = asyncio.create_task(asyncio.to_thread(service.available, today, tomorrow))
    rooms, free, actual = await asyncio.gather(rooms_task, free_task,
                                               asyncio.to_thread(service.revenue))
    return SummaryOut(rooms=len(rooms), free_tonight=len(free), actual_revenue=actual,
                      cheapest_tonight=RoomOut.model_validate(free[0]) if free else None)
