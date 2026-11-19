from unittest.mock import AsyncMock

import pytest

from hotel_booking.domain.async_flow import reserve_with_confirmation
from hotel_booking.domain.models import Guest
from hotel_booking.domain.services import BookingService
from hotel_booking.domain.value_objects import DateRange


@pytest.mark.asyncio
async def test_async_gateway_confirms_booking(service: BookingService, guest: Guest,
                                              stay: DateRange) -> None:
    gateway = AsyncMock()
    gateway.confirm.return_value = "CONF-77"
    booking, code = await reserve_with_confirmation(service, gateway, 101, guest, stay)
    assert code == "CONF-77" and booking.is_active
    gateway.confirm.assert_awaited_once_with(101, stay)


@pytest.mark.asyncio
async def test_async_gateway_failure_cancels_booking(service: BookingService, guest: Guest,
                                                     stay: DateRange) -> None:
    gateway = AsyncMock()
    gateway.confirm.side_effect = TimeoutError("channel manager timeout")
    with pytest.raises(TimeoutError):
        await reserve_with_confirmation(service, gateway, 101, guest, stay)
    assert 101 in [r.number for r in service.find_available(stay)]
