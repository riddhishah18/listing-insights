from datetime import date
from decimal import Decimal

import factory
import pytest
from django.utils import timezone

from apps.ygl.models import Listing, SyncRun


@pytest.fixture(autouse=True)
def ygl_settings(settings):
    settings.YGL_API_KEY = "test-key"
    settings.YGL_API_URL = "https://example.test/ygl"
    settings.YGL_REQUEST_DELAY_MS = 0
    settings.YGL_PAGE_SIZE = 100


class SyncRunFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = SyncRun

    status = SyncRun.Status.SUCCESS
    triggered_by = SyncRun.TriggeredBy.MANUAL
    completed_at = factory.LazyFunction(timezone.now)


class ListingFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Listing

    ygl_id = factory.Sequence(lambda n: str(1000 + n))
    source = Listing.Source.YGL
    source_type = Listing.SourceType.INTERNAL
    city = "Boston"
    neighborhood = "Roxbury"
    status = Listing.Status.ONMARKET
    status_date = factory.LazyFunction(timezone.now)
    current_cycle_started_at = factory.LazyFunction(timezone.now)
    last_synced_at = factory.LazyFunction(timezone.now)
    price = Decimal("3000.00")
    beds = Decimal("2.0")
    baths = Decimal("1.0")
    street_number = "20"
    street_name = "Winthrop St."
    latitude = Decimal("42.326481")
    longitude = Decimal("-71.081935")
    available_date = date(2026, 9, 1)
