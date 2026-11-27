"""Демонстрація рейтингу підтверджених бронювань."""

from decimal import Decimal
from pathlib import Path

from core import rank_bookings


def run() -> None:
    data = Path(__file__).with_name("sample_data.json")
    bookings = rank_bookings(data, tariffs={"suite": Decimal("1.20")})
    print("ТОП-3 підтверджених бронювань")
    for position, booking in enumerate(bookings, start=1):
        print(
            f"{position}. {booking.guest} | {booking.room_type} | "
            f"{booking.nights} ночі | {booking.total_price:.2f} грн"
        )
