from collections import Counter, defaultdict
from datetime import timedelta
from decimal import Decimal
from statistics import median
from typing import Any

from django.core.paginator import Paginator
from django.db.models import Count, Max, Q
from django.utils import timezone

from apps.ygl.models import Listing, ListingChange, SyncRun

ACTIVE_STATUSES = [Listing.Status.ONMARKET, Listing.Status.APP]
SOURCE_LABELS = {
    "internal": "Internal",
    "data_entry_service": "DES",
    "public_info": "Public Info",
    "direct_posting": "Direct Posting",
    "mls": "MLS",
    "unknown": "Unknown",
}


def _days_between(start, end) -> int | None:
    if not start or not end:
        return None
    return max(0, int((end - start).total_seconds() // 86400))


def _source_filter(qs, source: str | None):
    return qs if not source or source == "all" else qs.filter(source_type=source)


def kpi_strip() -> list[dict[str, Any]]:
    now = timezone.now()
    start_week = now - timedelta(days=now.weekday())
    prev_week = start_week - timedelta(days=7)
    active = Listing.objects.filter(status__in=ACTIVE_STATUSES)
    dom_values = [_days_between(l.current_cycle_started_at, now) for l in active.exclude(current_cycle_started_at__isnull=True)]
    dom_values = [d for d in dom_values if d is not None]
    scores = list(active.values_list("completeness_score", flat=True))
    return [
        {"label": "Active listings", "value": active.count(), "delta": "live"},
        {"label": "New this week", "value": Listing.objects.filter(create_date__gte=start_week).count(), "delta": f"prev {Listing.objects.filter(create_date__gte=prev_week, create_date__lt=start_week).count()}"},
        {"label": "Offmarket this week", "value": Listing.objects.filter(status__in=[Listing.Status.OFFMARKET, Listing.Status.INFERRED_OFFMARKET], status_date__gte=start_week).count(), "delta": f"prev {Listing.objects.filter(status__in=[Listing.Status.OFFMARKET, Listing.Status.INFERRED_OFFMARKET], status_date__gte=prev_week, status_date__lt=start_week).count()}"},
        {"label": "Median days on market", "value": int(median(dom_values)) if dom_values else 0, "delta": "active"},
        {"label": "Median completeness", "value": int(median(scores)) if scores else 0, "delta": "/100"},
    ]


def listings_by_source_today() -> list[dict[str, Any]]:
    rows = Listing.objects.filter(status__in=ACTIVE_STATUSES).values("source_type").annotate(value=Count("id")).order_by("source_type")
    return [{"label": SOURCE_LABELS.get(row["source_type"], row["source_type"]), "source_type": row["source_type"], "value": row["value"]} for row in rows]


def map_markers(source_types: list[str] | None = None, status: str | None = None) -> list[dict[str, Any]]:
    qs = Listing.objects.filter(status__in=ACTIVE_STATUSES, latitude__isnull=False, longitude__isnull=False)
    if source_types:
        qs = qs.filter(source_type__in=source_types)
    if status in ACTIVE_STATUSES:
        qs = qs.filter(status=status)
    return [
        {
            "id": l.ygl_id,
            "lat": float(l.latitude),
            "lng": float(l.longitude),
            "source_type": l.source_type,
            "status": l.status,
            "label": f"{l.street_number} {l.street_name} {l.unit}".strip(),
        }
        for l in qs[:5000]
    ]


def new_listings_by_period_by_source(period: str = "wow", source: str = "all") -> list[dict[str, Any]]:
    days = 30 if period == "dod" else 365 if period == "mom" else 84
    qs = _source_filter(Listing.objects.filter(create_date__gte=timezone.now() - timedelta(days=days)), source)
    buckets: dict[str, Counter] = defaultdict(Counter)
    for listing in qs:
        local = timezone.localtime(listing.create_date)
        if period == "dod":
            key = local.strftime("%m/%d")
        elif period == "mom":
            key = local.strftime("%Y-%m")
        else:
            iso = local.isocalendar()
            key = f"{iso.year}-W{iso.week:02d}"
        buckets[key][listing.source_type] += 1
    return [{"period": key, **dict(counter)} for key, counter in sorted(buckets.items())]


def price_drop_pct_by_neighborhood(window_days: int = 30, source: str = "all") -> list[dict[str, Any]]:
    since = timezone.now() - timedelta(days=window_days)
    active = _source_filter(Listing.objects.filter(status__in=ACTIVE_STATUSES), source)
    active_counts = dict(active.values_list("neighborhood").annotate(count=Count("id")).order_by("-count")[:20])
    drops = ListingChange.objects.filter(field_name="price", observed_at__gte=since, listing__neighborhood__in=active_counts.keys())
    counts: Counter = Counter()
    for change in drops:
        try:
            if Decimal(str(change.new_value)) < Decimal(str(change.old_value)):
                counts[change.listing.neighborhood] += 1
        except Exception:
            continue
    return [
        {"neighborhood": n or "Unknown", "active_count": total, "drop_count": counts[n], "pct": round((counts[n] / total) * 100, 1) if total else 0}
        for n, total in active_counts.items()
    ]


def dom_distribution_by_neighborhood(top_n: int | None = 12, source: str = "all") -> list[dict[str, Any]]:
    now = timezone.now()
    qs = _source_filter(Listing.objects.exclude(current_cycle_started_at__isnull=True), source)
    neighborhoods = list(qs.values("neighborhood").annotate(count=Count("id")).order_by("-count").values_list("neighborhood", flat=True))
    if top_n:
        neighborhoods = neighborhoods[:top_n]
    data = []
    for n in neighborhoods:
        days = [
            _days_between(l.current_cycle_started_at, l.status_date if l.status in [Listing.Status.OFFMARKET, Listing.Status.INFERRED_OFFMARKET] and l.status_date else now)
            for l in qs.filter(neighborhood=n)
        ]
        days = sorted(d for d in days if d is not None)
        if days:
            data.append({"neighborhood": n or "Unknown", "values": days})
    return data


def offmarket_counts(period: str = "wow") -> list[dict[str, Any]]:
    days = 30 if period == "dod" else 365 if period == "mom" else 84
    rows = ListingChange.objects.filter(field_name="status", new_value__in=[Listing.Status.OFFMARKET, Listing.Status.INFERRED_OFFMARKET], observed_at__gte=timezone.now() - timedelta(days=days))
    counts: Counter = Counter()
    for row in rows:
        local = timezone.localtime(row.observed_at)
        key = local.strftime("%m/%d") if period == "dod" else local.strftime("%Y-%m") if period == "mom" else f"{local.isocalendar().year}-W{local.isocalendar().week:02d}"
        counts[key] += 1
    return [{"period": key, "count": counts[key]} for key in sorted(counts)]


def completeness_distribution(source: str = "all") -> list[dict[str, Any]]:
    qs = _source_filter(Listing.objects.filter(status__in=ACTIVE_STATUSES), source)
    counts: Counter = Counter((score // 10) * 10 for score in qs.values_list("completeness_score", flat=True))
    return [{"bucket": f"{i}-{min(i + 9, 100)}", "count": counts[i]} for i in range(0, 101, 10)]


def stale_active_listings(threshold_days: int = 30, limit: int = 25) -> list[Listing]:
    return list(Listing.objects.filter(status__in=ACTIVE_STATUSES, update_date__lt=timezone.now() - timedelta(days=threshold_days)).order_by("update_date")[:limit])


def agency_leaderboard(source: str = "all", limit: int = 20) -> list[dict[str, Any]]:
    qs = _source_filter(Listing.objects.filter(status__in=ACTIVE_STATUSES), source)
    rows = qs.values("agency__name", "agency__agency_id").annotate(active_count=Count("id")).order_by("-active_count")[:limit]
    return [{"agency": row["agency__name"] or row["agency__agency_id"] or "Unknown", "active_count": row["active_count"]} for row in rows]


def price_change_leaders(window_days: int = 14, limit: int = 10) -> list[dict[str, Any]]:
    rows = []
    for change in ListingChange.objects.filter(field_name="price", observed_at__gte=timezone.now() - timedelta(days=window_days)).select_related("listing"):
        try:
            old, new = Decimal(str(change.old_value)), Decimal(str(change.new_value))
        except Exception:
            continue
        if new < old:
            rows.append({"listing": change.listing, "old": old, "new": new, "drop": old - new, "pct": round(float((old - new) / old * 100), 1) if old else 0})
    return sorted(rows, key=lambda row: row["drop"], reverse=True)[:limit]


def application_funnel(window_days: int = 30) -> dict[str, int]:
    since = timezone.now() - timedelta(days=window_days)
    return {
        "to_app": ListingChange.objects.filter(field_name="status", new_value=Listing.Status.APP, observed_at__gte=since).count(),
        "to_offmarket": ListingChange.objects.filter(field_name="status", new_value__in=[Listing.Status.OFFMARKET, Listing.Status.INFERRED_OFFMARKET], observed_at__gte=since).count(),
        "active_apps": Listing.objects.filter(status=Listing.Status.APP).count(),
    }


def source_mix_trend(period: str = "wow") -> list[dict[str, Any]]:
    return new_listings_by_period_by_source(period=period)


def top_neighborhoods(source: str | None = None, limit: int = 20) -> list[str]:
    qs = Listing.objects.all()
    if source == "MLS":
        qs = qs.filter(source=Listing.Source.MLS)
    elif source == "YGL":
        qs = qs.filter(source=Listing.Source.YGL)
    return list(qs.exclude(neighborhood="").values("neighborhood").annotate(count=Count("id")).order_by("-count").values_list("neighborhood", flat=True)[:limit])


def mls_agent_table(search: str = "", min_active: int = 1, activity: str = "all", neighborhood: str = "", sort: str = "-active_count", page: int = 1, per_page: int = 50):
    qs = Listing.objects.filter(source=Listing.Source.MLS).exclude(mls_agent_name="")
    if search:
        qs = qs.filter(Q(mls_agent_name__icontains=search) | Q(mls_office_name__icontains=search))
    if neighborhood:
        qs = qs.filter(neighborhood=neighborhood)
    grouped = []
    for key in qs.values("mls_agent_name", "mls_office_name", "mls_agent_phone", "mls_office_phone").annotate(all_time_count=Count("id"), last_update=Max("update_date")):
        agent_qs = qs.filter(mls_agent_name=key["mls_agent_name"], mls_office_name=key["mls_office_name"])
        active_count = agent_qs.filter(status__in=ACTIVE_STATUSES).count()
        if active_count < min_active:
            continue
        last_update = key["last_update"]
        days_idle = _days_between(last_update, timezone.now()) if last_update else 99999
        if activity == "active" and days_idle > 7:
            continue
        if activity == "idle" and not (8 <= days_idle <= 30):
            continue
        if activity == "stale" and days_idle <= 30:
            continue
        ended = agent_qs.filter(status__in=[Listing.Status.OFFMARKET, Listing.Status.INFERRED_OFFMARKET], status_date__gte=timezone.now() - timedelta(days=180)).exclude(current_cycle_started_at__isnull=True)
        dtrs = [_days_between(l.current_cycle_started_at, l.status_date) for l in ended]
        grouped.append({
            **key,
            "active_count": active_count,
            "neighborhoods": list(agent_qs.exclude(neighborhood="").values_list("neighborhood", flat=True).distinct()[:8]),
            "avg_days_to_rent": int(median([d for d in dtrs if d is not None])) if dtrs else None,
            "activity_tier": "green" if days_idle <= 7 else "yellow" if days_idle <= 30 else "red",
        })
    reverse = sort.startswith("-")
    sort_key = sort.lstrip("-")
    grouped.sort(key=lambda row: row.get(sort_key) or 0, reverse=reverse)
    return Paginator(grouped, per_page).get_page(page)


def stalest_ygl_listings(
    source_type: str = "all",
    min_dom: int = 30,
    max_dom: int | None = None,
    price_range: str = "all",
    neighborhood: str = "",
    sort: str = "dom_desc",
    limit: int | None = None,
) -> list[dict[str, Any]]:
    qs = Listing.objects.filter(source=Listing.Source.YGL, status__in=ACTIVE_STATUSES).exclude(current_cycle_started_at__isnull=True)
    if source_type != "all":
        qs = qs.filter(source_type=source_type)
    if neighborhood:
        qs = qs.filter(neighborhood=neighborhood)
    qs = qs.filter(current_cycle_started_at__lte=timezone.now() - timedelta(days=min_dom))
    if max_dom is not None:
        qs = qs.filter(current_cycle_started_at__gte=timezone.now() - timedelta(days=max_dom))
    if price_range == "low":
        qs = qs.filter(price__lte=2500)
    elif price_range == "mid":
        qs = qs.filter(price__gt=2500, price__lte=4000)
    elif price_range == "upper":
        qs = qs.filter(price__gt=4000, price__lte=6000)
    elif price_range == "lux":
        qs = qs.filter(price__gt=6000)
    recent_drops = set(
        ListingChange.objects.filter(field_name="price", observed_at__gte=timezone.now() - timedelta(days=30)).values_list("listing_id", flat=True)
    )
    ordered = qs.order_by("-current_cycle_started_at" if sort == "dom_asc" else "current_cycle_started_at")
    if limit is not None:
        ordered = ordered[:limit]
    return [
        {"listing": l, "dom": _days_between(l.current_cycle_started_at, timezone.now()), "had_price_drop": l.id in recent_drops}
        for l in ordered
    ]


def latest_sync() -> SyncRun | None:
    return SyncRun.objects.filter(status=SyncRun.Status.SUCCESS).order_by("-completed_at").first()
