import pytest
from django.utils import timezone

from apps.dashboard import analytics
from apps.ygl.models import Listing


@pytest.mark.django_db
def test_listings_by_source_today_groups_active(listing_factory):
    listing_factory(source_type=Listing.SourceType.INTERNAL)
    listing_factory(source_type=Listing.SourceType.MLS, source=Listing.Source.MLS)
    listing_factory(source_type=Listing.SourceType.MLS, source=Listing.Source.MLS, status=Listing.Status.OFFMARKET)

    rows = analytics.listings_by_source_today()
    assert {row["source_type"]: row["value"] for row in rows} == {"internal": 1, "mls": 1}


@pytest.fixture
def listing_factory():
    from conftest import ListingFactory

    return ListingFactory
