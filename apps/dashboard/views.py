from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from apps.ygl.models import Listing

from . import analytics
from .filters import SOURCE_CHOICES, YGL_SOURCE_CHOICES


def _positive_int(value: str | None, default: int | None = None) -> int | None:
    try:
        parsed = int(value) if value not in (None, "") else default
    except (TypeError, ValueError):
        return default
    if parsed is None:
        return None
    return max(0, parsed)


@login_required
def overview(request: HttpRequest) -> HttpResponse:
    context = {
        "active_tab": "overview",
        "kpis": analytics.kpi_strip(),
        "source_today": analytics.listings_by_source_today(),
        "map_markers": analytics.map_markers(),
        "new_listings": analytics.new_listings_by_period_by_source(),
        "price_drops": analytics.price_drop_pct_by_neighborhood(),
        "dom_distribution": analytics.dom_distribution_by_neighborhood(),
        "offmarket_counts": analytics.offmarket_counts(),
        "completeness_distribution": analytics.completeness_distribution(),
        "stale_active": analytics.stale_active_listings(),
        "agency_leaderboard": analytics.agency_leaderboard(),
        "price_leaders": analytics.price_change_leaders(),
        "funnel": analytics.application_funnel(),
        "source_mix": analytics.source_mix_trend(),
        "source_choices": SOURCE_CHOICES,
    }
    return render(request, "dashboard/overview.html", context)


@login_required
def mls_agents(request: HttpRequest) -> HttpResponse:
    page = analytics.mls_agent_table(
        search=request.GET.get("q", ""),
        min_active=int(request.GET.get("min_active") or 1),
        activity=request.GET.get("activity", "all"),
        neighborhood=request.GET.get("neighborhood", ""),
        sort=request.GET.get("sort", "-active_count"),
        page=int(request.GET.get("page") or 1),
    )
    return render(
        request,
        "dashboard/mls_agents.html",
        {
            "active_tab": "mls_agents",
            "page_obj": page,
            "neighborhoods": analytics.top_neighborhoods("MLS"),
            "params": request.GET,
        },
    )


@login_required
def stalest(request: HttpRequest) -> HttpResponse:
    min_dom = _positive_int(request.GET.get("min_dom"), 30) or 0
    max_dom = _positive_int(request.GET.get("max_dom"))
    sort = request.GET.get("sort", "dom_desc")
    rows = analytics.stalest_ygl_listings(
        source_type=request.GET.get("source_type", "all"),
        min_dom=min_dom,
        max_dom=max_dom,
        price_range=request.GET.get("price_range", "all"),
        neighborhood=request.GET.get("neighborhood", ""),
        sort=sort,
        limit=None,
    )
    page_obj = Paginator(rows, 100).get_page(int(request.GET.get("page") or 1))
    query_params = request.GET.copy()
    query_params.pop("page", None)
    return render(
        request,
        "dashboard/stalest.html",
        {
            "active_tab": "stalest",
            "page_obj": page_obj,
            "total_count": len(rows),
            "min_dom": min_dom,
            "max_dom": max_dom,
            "sort": sort,
            "source_choices": YGL_SOURCE_CHOICES,
            "neighborhoods": analytics.top_neighborhoods("YGL"),
            "params": request.GET,
            "pagination_query": query_params.urlencode(),
        },
    )


@login_required
def listing_detail_modal(request: HttpRequest, listing_id: int) -> HttpResponse:
    listing = get_object_or_404(Listing.objects.prefetch_related("changes"), id=listing_id)
    return render(request, "dashboard/partials/listing_detail.html", {"listing": listing})
