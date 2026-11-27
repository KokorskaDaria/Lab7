import json
from decimal import Decimal
from functools import partial
from io import StringIO
from pathlib import Path

import pytest

from core import normalize, pipeline, rank_bookings
from loaders import load_bookings
from models import Booking

DATA = Path(__file__).resolve().parents[1]
TARIFFS = {"suite": Decimal("1.20")}


def test_pipeline_order_and_empty() -> None:
    assert pipeline(3, lambda x: x + 1, lambda x: x * 2, lambda x: x + 1) == 9
    assert pipeline(3) == 3


def test_partial_and_operator_normalization() -> None:
    row = load_bookings(DATA / "sample_data.json")[0]
    with_tariffs = partial(normalize, tariffs=TARIFFS)
    result = with_tariffs(row)
    assert (result.guest, result.room_type, result.status) == ("Олена Коваль", "suite", "confirmed")
    assert result.total_price == Decimal("5400")
    assert normalize(row, tariffs={}).total_price == Decimal("4500")
    assert row["guest"] == "  олена коваль  "


@pytest.mark.parametrize("suffix", ["json", "csv"])
def test_singledispatch_formats(suffix: str) -> None:
    path = DATA / f"sample_data.{suffix}"
    content = path.read_text(encoding="utf-8")
    expected = rank_bookings(DATA / "sample_data.json", tariffs=TARIFFS)
    with path.open(encoding="utf-8", newline="") as opened:
        assert rank_bookings(opened, tariffs=TARIFFS) == expected
        assert not opened.closed
    for source in (path, str(path), content, StringIO(content)):
        assert rank_bookings(source, tariffs=TARIFFS) == expected
    ready = json.loads((DATA / "sample_data.json").read_text(encoding="utf-8"))
    copied = load_bookings(ready)
    assert copied == ready and copied[0] is not ready[0]
    assert rank_bookings(ready, tariffs=TARIFFS) == expected


def test_confirmed_rank_top_and_tie() -> None:
    data = DATA / "sample_data.json"
    ranked = rank_bookings(data, top=2, tariffs=TARIFFS)
    assert [booking.guest for booking in ranked] == ["Олена Коваль", "Антон Бойко"]
    assert [booking.total_price for booking in ranked] == [Decimal("5400"), Decimal("3800")]
    assert rank_bookings(data, top=0) == []
    assert rank_bookings([]) == []
    with pytest.raises(ValueError):
        rank_bookings(data, top=-1)


def test_total_ordering() -> None:
    low, high = reversed(rank_bookings(DATA / "sample_data.json", top=2, tariffs=TARIFFS))
    assert low < high and low <= high and high > low and high >= low
    assert low == low and high != low and low <= low and high >= high
    assert sorted([high, low]) == [low, high]
    assert Booking.__eq__(low, object()) is NotImplemented
    assert Booking.__lt__(low, object()) is NotImplemented


def test_invalid_sources_and_data() -> None:
    with pytest.raises(TypeError):
        load_bookings(42)
    with pytest.raises(ValueError):
        load_bookings([{}, 42])
    with pytest.raises(ValueError):
        load_bookings("name,price\nA,4")
    row = load_bookings(DATA / "sample_data.json")[0]
    with pytest.raises(ValueError):
        rank_bookings([{**row, "price": "NaN"}])
