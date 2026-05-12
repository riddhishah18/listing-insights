from decimal import Decimal, InvalidOperation
from typing import Any

from .classification import choose_source_type

TRACKED_FIELDS = ("status", "price", "fee", "source_type")


def _decimal_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    try:
        return str(Decimal(str(value)).quantize(Decimal("0.01")))
    except (InvalidOperation, ValueError):
        return str(value)


def _raw_value(raw: dict[str, Any], field: str, incoming_source_type: str | None = None) -> Any:
    if field == "price":
        return _decimal_or_none(raw.get("price"))
    if field == "source_type":
        return incoming_source_type or raw.get("source_type")
    return raw.get(field)


def _model_value(listing: Any, field: str) -> Any:
    value = getattr(listing, field, None)
    return _decimal_or_none(value) if field == "price" else value


def diff_tracked_fields(listing: Any, raw: dict[str, Any], incoming_source_type: str | None = None) -> list[dict[str, Any]]:
    changes = []
    for field in TRACKED_FIELDS:
        old = _model_value(listing, field)
        new = _raw_value(raw, field, incoming_source_type)
        if field == "source_type" and old and new:
            new = choose_source_type(old, new)
        if old is None and new is None:
            continue
        if old != new:
            changes.append({"field_name": field, "old_value": old, "new_value": new})
    return changes
