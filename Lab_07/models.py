"""Модель бронювання та правила порівняння."""

from dataclasses import dataclass
from decimal import Decimal
from functools import total_ordering


@total_ordering
@dataclass(frozen=True, eq=False)
class Booking:
    guest: str
    nights: int
    room_type: str
    price: Decimal
    status: str
    total_price: Decimal

    def _order_key(self) -> tuple[Decimal, str, str]:
        return self.total_price, self.guest, self.room_type

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Booking):
            return NotImplemented
        return self._order_key() == other._order_key()

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Booking):
            return NotImplemented
        return self._order_key() < other._order_key()

    def __hash__(self) -> int:
        return hash(self._order_key())
