from typing import Any


def _filled(value: Any) -> bool:
    return value not in (None, "", [], {}, ())


def _length(value: Any) -> int:
    return len(value or [])


def compute_completeness(listing: Any) -> int:
    score = 0
    score += 5 if _filled(getattr(listing, "price", None)) else 0
    score += 5 if _filled(getattr(listing, "beds", None)) else 0
    score += 5 if _filled(getattr(listing, "baths", None)) else 0
    score += 5 if all(_filled(getattr(listing, f, None)) for f in ("street_number", "street_name", "city")) else 0
    score += 5 if _filled(getattr(listing, "latitude", None)) and _filled(getattr(listing, "longitude", None)) else 0
    score += 5 if _filled(getattr(listing, "available_date", None)) else 0
    score += 5 if _filled(getattr(listing, "status", None)) else 0
    score += 5 if _filled(getattr(listing, "source_type", None)) else 0

    total_photos = _length(getattr(listing, "photos", [])) + _length(getattr(listing, "unit_photos", [])) + _length(getattr(listing, "building_photos", []))
    score += 5 if total_photos >= 1 else 0
    score += 5 if total_photos >= 5 else 0
    descriptions = f"{getattr(listing, 'building_description', '') or ''} {getattr(listing, 'unit_description', '') or ''}".strip()
    score += 5 if len(descriptions) >= 50 else 0
    total_features = _length(getattr(listing, "features", [])) + _length(getattr(listing, "unit_features", [])) + _length(getattr(listing, "building_features", []))
    score += 5 if total_features >= 3 else 0
    score += 5 if _filled(getattr(listing, "square_footage", None)) else 0
    building_type = (getattr(listing, "building_type", "") or "").lower()
    score += 5 if _filled(getattr(listing, "unit", None)) or "single" in building_type else 0

    score += 3 if _filled(getattr(listing, "pet", None)) else 0
    score += 3 if _filled(getattr(listing, "laundry", None)) else 0
    score += 3 if _filled(getattr(listing, "parking", None)) else 0
    score += 3 if _filled(getattr(listing, "heat_source", None)) else 0
    score += 3 if _length(getattr(listing, "rent_includes", [])) >= 1 else 0

    score += 5 if _filled(getattr(listing, "fee", None)) else 0
    score += 5 if _length(getattr(listing, "move_in_costs", [])) >= 1 else 0
    score += 2 if _length(getattr(listing, "virtual_tours", [])) >= 1 else 0
    score += 3 if _length(getattr(listing, "photos_360", [])) >= 1 else 0
    return max(0, min(100, int(score)))
