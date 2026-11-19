"""Pydantic schemas of the REST API (validation + response models)."""

from datetime import date
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

RoomType = Literal["single", "double", "suite"]


class RoomCreate(BaseModel):
    number: int = Field(gt=0, le=9999, examples=[401])
    room_type: RoomType
    price: float = Field(gt=0, le=100_000, examples=[5200.0])


class RoomUpdate(BaseModel):
    price: float = Field(gt=0, le=100_000)


class RoomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    number: int
    room_type: RoomType
    price: float
    status: str


class GuestCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100, examples=["Olena Kovalenko"])
    email: EmailStr
    phone: str | None = Field(default=None, pattern=r"^\+?\d{10,15}$")


class GuestOut(GuestCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


class Stay(BaseModel):
    check_in: date
    check_out: date

    @model_validator(mode="after")
    def check_dates(self) -> Self:
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be after check_in")
        if (self.check_out - self.check_in).days > 60:
            raise ValueError("stay cannot be longer than 60 nights")
        return self


class ReservationCreate(Stay):
    room_number: int = Field(gt=0)
    guest_email: EmailStr


class ReservationOut(BaseModel):
    id: int
    room_number: int
    guest_email: str
    check_in: date
    check_out: date
    total: float
    status: str


class AvailabilityOut(BaseModel):
    room_number: int
    check_in: date
    check_out: date
    available: bool


class RevenueOut(BaseModel):
    nights: int
    potential: float
    actual: float


class SummaryOut(BaseModel):
    rooms: int
    free_tonight: int
    actual_revenue: float
    cheapest_tonight: RoomOut | None
