from decimal import Decimal
from types import SimpleNamespace

from apps.ygl.diffs import diff_tracked_fields


def listing(**kwargs):
    defaults = {"status": "ONMARKET", "price": Decimal("3000.00"), "fee": "", "source_type": "internal"}
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


def test_identical_returns_no_changes():
    raw = {"status": "ONMARKET", "price": 3000, "fee": ""}
    assert diff_tracked_fields(listing(), raw, "internal") == []


def test_status_change_returns_one_change():
    changes = diff_tracked_fields(listing(), {"status": "APP", "price": 3000, "fee": ""}, "internal")
    assert changes == [{"field_name": "status", "old_value": "ONMARKET", "new_value": "APP"}]


def test_price_change_uses_decimal_comparison():
    changes = diff_tracked_fields(listing(), {"status": "ONMARKET", "price": "2900", "fee": ""}, "internal")
    assert changes == [{"field_name": "price", "old_value": "3000.00", "new_value": "2900.00"}]


def test_all_tracked_values_change():
    changes = diff_tracked_fields(listing(source_type="mls"), {"status": "APP", "price": 2900, "fee": "50%"}, "internal")
    assert {c["field_name"] for c in changes} == {"status", "price", "fee", "source_type"}


def test_none_vs_none_is_not_a_change():
    changes = diff_tracked_fields(listing(price=None), {"status": "ONMARKET", "price": None, "fee": ""}, "internal")
    assert [c for c in changes if c["field_name"] == "price"] == []
