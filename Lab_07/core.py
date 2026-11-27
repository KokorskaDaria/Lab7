"""Функціональний конвеєр рейтингу готельних бронювань."""

from collections.abc import Callable, Mapping
from decimal import Decimal, InvalidOperation
from functools import partial, reduce
from operator import attrgetter, itemgetter, methodcaller
from typing import Any, cast

from loaders import Row, load_bookings
from models import Booking

get_fields = itemgetter("guest", "nights", "room_type", "price", "status")
strip = methodcaller("strip")
title = methodcaller("title")
casefold = methodcaller("casefold")
get_rank_fields = attrgetter("total_price", "guest", "room_type")


def pipeline(value: Any, *funcs: Callable[[Any], Any]) -> Any:
    return reduce(lambda result, step: step(result), funcs, value)


def normalize(row: Row, *, tariffs: Mapping[str, Decimal]) -> Booking:
    guest_raw, nights_raw, room_raw, price_raw, status_raw = get_fields(row)
    guest = title(strip(str(guest_raw)))
    room_type = casefold(strip(str(room_raw)))
    status = casefold(strip(str(status_raw)))
    nights = int(str(nights_raw))
    try:
        price = Decimal(str(price_raw))
    except InvalidOperation as exc:
        raise ValueError("Ціна за ніч має бути числом.") from exc
    if nights < 1 or not price.is_finite() or price < 0:
        raise ValueError("Кількість ночей має бути додатною, а ціна — скінченною й невід’ємною.")
    total_price = nights * price * tariffs.get(room_type, Decimal("1"))
    return Booking(guest, nights, room_type, price, status, total_price)


def is_confirmed(booking: Booking) -> bool:
    return booking.status == "confirmed"


def rank_key(booking: Booking) -> tuple[Decimal, str, str]:
    total, guest, room_type = get_rank_fields(booking)
    return -total, guest, room_type


def rank_bookings(
    source: object, top: int = 3, *, tariffs: Mapping[str, Decimal] | None = None
) -> list[Booking]:
    if top < 0:
        raise ValueError("Top-N має бути невід’ємним.")
    normalized_tariffs = {room.strip().casefold(): rate for room, rate in (tariffs or {}).items()}
    if any(not rate.is_finite() or rate < 0 for rate in normalized_tariffs.values()):
        raise ValueError("Коефіцієнти тарифів мають бути скінченними й невід’ємними.")

    normalize_booking = partial(normalize, tariffs=normalized_tariffs)
    result = pipeline(
        source,
        load_bookings,
        partial(map, normalize_booking),
        partial(filter, is_confirmed),
        partial(sorted, key=rank_key),
        itemgetter(slice(top)),
    )
    return cast(list[Booking], result)
