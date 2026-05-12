from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from apps.ygl.completeness import compute_completeness


def test_empty_stub_scores_zero():
    assert compute_completeness(SimpleNamespace()) == 0


def test_fully_populated_fixture_scores_100():
    listing = SimpleNamespace(
        price=Decimal("3000"),
        beds=2,
        baths=1,
        street_number="20",
        street_name="Winthrop",
        city="Boston",
        latitude=42.3,
        longitude=-71.0,
        available_date=date.today(),
        status="ONMARKET",
        source_type="internal",
        photos=["1", "2"],
        unit_photos=["3", "4"],
        building_photos=["5"],
        building_description="A bright and complete description that is definitely longer than fifty characters.",
        unit_description="",
        features=["A", "B", "C"],
        unit_features=[],
        building_features=[],
        square_footage=900,
        unit="3",
        building_type="",
        pet="Cats ok",
        laundry="In unit",
        parking={"type": "street"},
        heat_source="Gas",
        rent_includes=["Heat"],
        fee="100%",
        move_in_costs=[{"name": "First", "amount": 3000}],
        virtual_tours=["https://example.test"],
        photos_360=["https://example.test/360"],
    )
    assert compute_completeness(listing) == 100


def test_intermediate_fixture_scores_expected_buckets():
    listing = SimpleNamespace(
        price=Decimal("3000"),
        beds=2,
        baths=None,
        street_number="20",
        street_name="Winthrop",
        city="Boston",
        latitude=None,
        longitude=None,
        available_date=None,
        status="ONMARKET",
        source_type="mls",
        photos=["1"],
        unit_photos=[],
        building_photos=[],
        building_description="short",
        unit_description="",
        features=["A", "B", "C"],
        unit_features=[],
        building_features=[],
        square_footage=None,
        unit="",
        building_type="Single Family",
        pet="No pets",
        laundry="Common",
        parking=None,
        heat_source="Oil",
        rent_includes=[],
        fee="Negotiable",
        move_in_costs=[],
        virtual_tours=[],
        photos_360=[],
    )
    assert compute_completeness(listing) == 54
