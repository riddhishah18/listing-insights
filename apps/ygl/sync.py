import logging
import time
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from statistics import median
from typing import Any
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .api_client import ListingsPage, YGLClient
from .classification import choose_source_type, source_pulls
from .completeness import compute_completeness
from .diffs import diff_tracked_fields
from .models import Agency, Agent, Listing, ListingChange, MarketDailySnapshot, SyncRun

logger = logging.getLogger(__name__)
NYC = ZoneInfo("America/New_York")
UTC = ZoneInfo("UTC")
ACTIVE_STATUSES = {Listing.Status.ONMARKET, Listing.Status.APP}


def parse_ygl_datetime(raw: str | None) -> datetime | None:
    if not raw:
        return None
    naive = datetime.strptime(raw, "%Y-%m-%d %H:%M:%S")
    return naive.replace(tzinfo=NYC).astimezone(UTC)


def parse_ygl_date(raw: str | None):
    if not raw:
        return None
    return datetime.strptime(raw, "%m/%d/%Y").date()


def _decimal(value: Any) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None


def _int(value: Any) -> int | None:
    try:
        return int(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _clean_text(value: Any) -> str:
    return (str(value) if value is not None else "").replace("\r\n", "\n")


def _list(value: Any) -> list:
    return value if isinstance(value, list) else []


def _get_or_update_agency(raw: dict[str, Any]) -> Agency | None:
    agency_id = raw.get("AgencyID") or raw.get("agencyId")
    if not agency_id:
        return None
    agency, _ = Agency.objects.get_or_create(agency_id=str(agency_id))
    office = raw.get("mlsOfficeName")
    if office and agency.name != office:
        agency.name = office
        agency.save(update_fields=["name", "last_seen_at"])
    return agency


def _get_or_update_agent(raw: dict[str, Any], agency: Agency | None) -> Agent | None:
    agent_id = raw.get("listingAgentID")
    if not agent_id:
        return None
    agent, _ = Agent.objects.get_or_create(listing_agent_id=str(agent_id), defaults={"agency": agency})
    changed = []
    for field, key in (("display_name", "mlsAgentName"), ("office_name", "mlsOfficeName")):
        value = raw.get(key) or ""
        if value and getattr(agent, field) != value:
            setattr(agent, field, value)
            changed.append(field)
    if agency and agent.agency_id != agency.id:
        agent.agency = agency
        changed.append("agency")
    if changed:
        agent.save(update_fields=[*changed, "last_seen_at"])
    return agent


def apply_raw_to_listing(listing: Listing, raw: dict[str, Any], sync_run: SyncRun, source_type: str, created: bool = False) -> None:
    prev_status = None if created else listing.status
    agency = _get_or_update_agency(raw)
    agent = _get_or_update_agent(raw, agency)
    new_status = raw.get("status") or Listing.Status.ONMARKET
    new_status_date = parse_ygl_datetime(raw.get("statusDate"))
    if new_status not in Listing.Status.values:
        logger.warning("Unknown YGL status %s for listing %s", new_status, raw.get("id"))

    if new_status in ACTIVE_STATUSES and prev_status not in ACTIVE_STATUSES:
        listing.current_cycle_started_at = new_status_date

    listing.external_id = raw.get("externalId") or ""
    listing.source = raw.get("source") or Listing.Source.YGL
    listing.source_type = choose_source_type(listing.source_type, source_type)
    listing.agency = agency
    listing.agent = agent
    listing.mls_agent_name = raw.get("mlsAgentName") or ""
    listing.mls_agent_phone = raw.get("mlsAgentPhone") or ""
    listing.mls_office_name = raw.get("mlsOfficeName") or ""
    listing.mls_office_phone = raw.get("mlsOfficePhone") or ""
    listing.street_number = raw.get("streetNumber") or ""
    listing.street_name = raw.get("streetName") or ""
    listing.unit = raw.get("unit") or ""
    listing.city = raw.get("city") or ""
    listing.neighborhood = raw.get("neighborhood") or ""
    listing.state = raw.get("state") or "MA"
    listing.zip = raw.get("zip") or ""
    listing.latitude = _decimal(raw.get("latitude"))
    listing.longitude = _decimal(raw.get("longitude"))
    listing.building_type = raw.get("buildingType") or ""
    listing.beds = _decimal(raw.get("beds"))
    listing.bed_info = str(raw.get("bedInfo") or "")
    listing.baths = _decimal(raw.get("baths"))
    listing.total_rooms = _int(raw.get("room"))
    listing.square_footage = _int(raw.get("squareFootage"))
    listing.unit_level = raw.get("unitLevel") or ""
    listing.price = _decimal(raw.get("price"))
    listing.fee = str(raw.get("fee") or "")
    listing.fee_additional_info = _clean_text(raw.get("feeAdditionalInfo"))
    listing.status = new_status
    listing.status_date = new_status_date
    listing.available_date = parse_ygl_date(raw.get("availableDate"))
    listing.pet = raw.get("pet") or ""
    listing.student_policy = raw.get("studentPolicy") or ""
    listing.laundry = raw.get("laundry") or ""
    listing.heat_source = raw.get("heatSource") or ""
    listing.parking = raw.get("parking")
    listing.rent_includes = _list(raw.get("rentIncludes"))
    listing.title = _clean_text(raw.get("title"))
    listing.building_description = _clean_text(raw.get("buildingDescription"))
    listing.unit_description = _clean_text(raw.get("unitDescription"))
    listing.features = _list(raw.get("features"))
    listing.unit_features = _list(raw.get("unitFeatures"))
    listing.building_features = _list(raw.get("buildingFeatures"))
    listing.tags = _list(raw.get("tags"))
    listing.photos = _list(raw.get("photos"))
    listing.unit_photos = _list(raw.get("unitPhotos"))
    listing.building_photos = _list(raw.get("buildingPhotos"))
    listing.photos_360 = _list(raw.get("photos360") or raw.get("photos_360"))
    listing.virtual_tours = _list(raw.get("virtualTours"))
    listing.move_in_costs = _list(raw.get("moveInCosts"))
    listing.additional_fees = _list(raw.get("additionalFees"))
    listing.create_date = parse_ygl_datetime(raw.get("createDate"))
    listing.update_date = parse_ygl_datetime(raw.get("updateDate"))
    listing.last_synced_at = timezone.now()
    listing.last_seen_in_sync = sync_run
    listing.completeness_score = compute_completeness(listing)


def log_changes(listing: Listing, sync_run: SyncRun, changes: list[dict[str, Any]]) -> int:
    ListingChange.objects.bulk_create(
        [
            ListingChange(
                listing=listing,
                sync_run=sync_run,
                field_name=change["field_name"],
                old_value=change["old_value"],
                new_value=change["new_value"],
            )
            for change in changes
        ]
    )
    return len(changes)


def paginate_listings(source_type: str, sync_run: SyncRun, client: YGLClient | None = None):
    client = client or YGLClient()
    pull = next(pull for pull in source_pulls() if pull.source_type == source_type)
    page_index = 1
    while True:
        page: ListingsPage = client.fetch_page(pull, page_index)
        sync_run.pages_fetched += 1
        if page.total is not None:
            sync_run.api_total_reported = max(sync_run.api_total_reported or 0, int(page.total))
        yield page
        fetched = page_index * settings.YGL_PAGE_SIZE
        if page.subtotal < settings.YGL_PAGE_SIZE or (page.total is not None and fetched >= int(page.total)):
            break
        time.sleep(settings.YGL_REQUEST_DELAY_MS / 1000)
        page_index += 1


def infer_offmarket(sync_run: SyncRun, seen_ygl_ids: set[str]) -> int:
    now = timezone.now()
    qs = Listing.objects.filter(status__in=ACTIVE_STATUSES).exclude(ygl_id__in=seen_ygl_ids)
    count = 0
    for listing in qs.iterator():
        old_status = listing.status
        listing.status = Listing.Status.INFERRED_OFFMARKET
        listing.status_date = now
        listing.last_synced_at = now
        listing.save(update_fields=["status", "status_date", "last_synced_at", "updated_at"])
        ListingChange.objects.create(
            listing=listing,
            sync_run=sync_run,
            field_name=ListingChange.FieldName.STATUS,
            old_value=old_status,
            new_value=Listing.Status.INFERRED_OFFMARKET,
        )
        count += 1
    return count


def build_daily_snapshot(sync_run: SyncRun) -> None:
    today = timezone.localdate()
    active_statuses = [Listing.Status.ONMARKET, Listing.Status.APP]
    rows: dict[tuple[str, str], dict[str, list[Any] | int]] = defaultdict(lambda: {"active": 0, "new": 0, "off": 0, "drop": 0, "prices": [], "scores": []})
    for listing in Listing.objects.all().only("source_type", "neighborhood", "status", "create_date", "status_date", "price", "completeness_score"):
        key = (listing.source_type, listing.neighborhood or "")
        row = rows[key]
        if listing.status in active_statuses:
            row["active"] += 1
            if listing.price is not None:
                row["prices"].append(listing.price)
            row["scores"].append(listing.completeness_score)
        if listing.create_date and timezone.localdate(listing.create_date) == today:
            row["new"] += 1
        if listing.status in [Listing.Status.OFFMARKET, Listing.Status.INFERRED_OFFMARKET] and listing.status_date and timezone.localdate(listing.status_date) == today:
            row["off"] += 1
    price_drops = ListingChange.objects.filter(field_name="price", observed_at__date=today, new_value__lt=models.F("old_value")) if False else []
    for key, row in rows.items():
        MarketDailySnapshot.objects.update_or_create(
            snapshot_date=today,
            source_type=key[0],
            neighborhood=key[1],
            defaults={
                "active_count": row["active"],
                "new_count": row["new"],
                "offmarket_count": row["off"],
                "price_drop_count": len(price_drops),
                "median_price": median(row["prices"]) if row["prices"] else None,
                "median_completeness": int(median(row["scores"])) if row["scores"] else None,
            },
        )


@transaction.atomic
def run_sync(triggered_by: str = SyncRun.TriggeredBy.SCHEDULE) -> int:
    sync_run = SyncRun.objects.create(status=SyncRun.Status.RUNNING, triggered_by=triggered_by)
    try:
        seen_ygl_ids: set[str] = set()
        for pull in source_pulls():
            for page in paginate_listings(pull.source_type, sync_run):
                for raw in page.listings:
                    ygl_id = str(raw.get("id") or raw.get("ID"))
                    if not ygl_id:
                        continue
                    listing, created = Listing.objects.get_or_create(
                        ygl_id=ygl_id,
                        defaults={"city": raw.get("city") or "", "last_synced_at": timezone.now()},
                    )
                    if created:
                        sync_run.listings_created += 1
                    else:
                        changes = diff_tracked_fields(listing, raw, pull.source_type)
                        sync_run.total_changes_logged += log_changes(listing, sync_run, changes) if changes else 0
                        sync_run.listings_updated += 1
                    apply_raw_to_listing(listing, raw, sync_run, pull.source_type, created=created)
                    listing.save()
                    sync_run.listings_seen += 1
                    seen_ygl_ids.add(ygl_id)
        marked = infer_offmarket(sync_run, seen_ygl_ids)
        sync_run.listings_marked_offmarket = marked
        sync_run.total_changes_logged += marked
        build_daily_snapshot(sync_run)
        sync_run.status = SyncRun.Status.SUCCESS
        return sync_run.id
    except Exception as exc:
        sync_run.status = SyncRun.Status.FAILED
        sync_run.error_message = str(exc)
        raise
    finally:
        sync_run.completed_at = timezone.now()
        sync_run.save()
