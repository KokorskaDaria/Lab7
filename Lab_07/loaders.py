"""Завантаження бронювань із JSON, CSV і готових записів."""

import csv
import json
from functools import singledispatch
from io import StringIO, TextIOBase
from pathlib import Path
from typing import cast

type Row = dict[str, object]


def _validate_rows(value: object) -> list[Row]:
    if not isinstance(value, list):
        raise ValueError("Очікується список записів.")
    rows = cast(list[object], value)
    if any(not isinstance(row, dict) for row in rows):
        raise ValueError("Кожен запис має бути словником.")
    return [dict(row) for row in cast(list[Row], rows)]


def _parse(text: str, suffix: str = "") -> list[Row]:
    text = text.removeprefix("\ufeff").strip()
    if suffix == ".json" or (suffix != ".csv" and text.startswith(("[", "{"))):
        return _validate_rows(json.loads(text))

    with StringIO(text, newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        required = {"guest", "nights", "room_type", "price", "status"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError("CSV має містити guest, nights, room_type, price, status.")
        return [dict(row) for row in reader]


@singledispatch
def load_bookings(source: object) -> list[Row]:
    raise TypeError(f"Непідтримуваний тип джерела: {type(source).__name__}")


@load_bookings.register
def _from_string(source: str) -> list[Row]:
    content = source.lstrip("\ufeff \r\n\t")
    if content.startswith(("[", "{")) or "\n" in content or "\r" in content:
        return _parse(source)
    if "," in content and Path(source).suffix.lower() not in {".json", ".csv"}:
        return _parse(source)
    return load_bookings(Path(source))


@load_bookings.register
def _from_path(source: Path) -> list[Row]:
    return _parse(source.read_text(encoding="utf-8-sig"), source.suffix.lower())


@load_bookings.register
def _from_stream(source: TextIOBase) -> list[Row]:
    name = getattr(source, "name", "")
    suffix = Path(name).suffix.lower() if isinstance(name, str) else ""
    return _parse(source.read(), suffix)


@load_bookings.register(list)
def _from_list(source: list[object]) -> list[Row]:
    return _validate_rows(source)
