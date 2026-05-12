import responses
import pytest
from django.utils import timezone

from apps.ygl.classification import SOURCE_TYPES
from apps.ygl.models import Listing, ListingChange, SyncRun
from apps.ygl.sync import parse_ygl_datetime, run_sync


def raw_listing(id, price=3000, status="ONMARKET", source="YGL"):
    return {
        "id": id,
        "source": source,
        "streetNumber": "20",
        "streetName": "Winthrop St.",
        "city": "Boston",
        "neighborhood": "Roxbury",
        "state": "MA",
        "latitude": 42.326481,
        "longitude": -71.081935,
        "createDate": "2026-05-01 10:00:00",
        "updateDate": "2026-05-11 11:07:54",
        "statusDate": "2026-05-11 11:07:54",
        "beds": 2,
        "bedInfo": "2",
        "room": 0,
        "baths": 1,
        "availableDate": "09/01/2026",
        "price": price,
        "status": status,
        "listingAgentID": 116769,
        "rentIncludes": [],
        "unitPhotos": [],
        "buildingPhotos": [],
        "photos": [],
        "unitFeatures": [],
        "buildingFeatures": [],
        "features": [],
        "tags": [],
        "moveInCosts": [],
        "additionalFees": [],
        "virtualTours": [],
    }


def queue_source_passes(payload_by_source):
    for source_type in SOURCE_TYPES:
        listings = payload_by_source.get(source_type, [])
        responses.add(
            responses.GET,
            "https://example.test/ygl",
            json={"subTotal": len(listings), "total": len(listings), "pageIndex": 1, "pageCount": 100, "listings": listings},
            status=200,
        )


def test_parse_ygl_datetime_assumes_eastern_and_stores_utc():
    parsed = parse_ygl_datetime("2026-05-11 11:07:54")
    assert parsed.tzinfo is not None
    assert parsed.hour == 15


@responses.activate
@pytest.mark.django_db
def test_run_sync_creates_changes_and_infers_offmarket():
    queue_source_passes({"internal": [raw_listing(1), raw_listing(2), raw_listing(3)]})
    sync_id = run_sync(triggered_by="manual")
    sync = SyncRun.objects.get(id=sync_id)
    assert sync.status == SyncRun.Status.SUCCESS
    assert Listing.objects.count() == 3
    assert ListingChange.objects.count() == 0
    assert Listing.objects.get(ygl_id="1").current_cycle_started_at == parse_ygl_datetime("2026-05-11 11:07:54")

    responses.reset()
    queue_source_passes({"internal": [raw_listing(1, price=2800), raw_listing(2)]})
    run_sync(triggered_by="manual")

    assert Listing.objects.get(ygl_id="1").price == 2800
    assert Listing.objects.get(ygl_id="3").status == Listing.Status.INFERRED_OFFMARKET
    assert ListingChange.objects.filter(field_name="price").count() == 1
    assert ListingChange.objects.filter(field_name="status", new_value=Listing.Status.INFERRED_OFFMARKET).count() == 1
    assert Listing.objects.get(ygl_id="3").current_cycle_started_at is not None
