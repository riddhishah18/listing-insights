from django.contrib import admin, messages

from .models import Agency, Agent, Listing, ListingChange, MarketDailySnapshot, SyncRun
from .tasks import run_full_sync


class ListingChangeInline(admin.TabularInline):
    model = ListingChange
    extra = 0
    readonly_fields = ("field_name", "old_value", "new_value", "observed_at", "sync_run")
    can_delete = False


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ("ygl_id", "status", "source", "source_type", "city", "neighborhood", "price", "completeness_score")
    list_filter = ("source", "source_type", "status", "city", "neighborhood")
    search_fields = ("ygl_id", "street_name", "mls_agent_name")
    inlines = [ListingChangeInline]


@admin.action(description="Run sync now")
def run_sync_now(modeladmin, request, queryset) -> None:
    run_full_sync.delay(triggered_by="manual")
    messages.success(request, "Roombae Insights sync enqueued.")


@admin.register(SyncRun)
class SyncRunAdmin(admin.ModelAdmin):
    list_display = ("started_at", "completed_at", "status", "triggered_by", "listings_seen", "listings_created", "listings_updated", "listings_marked_offmarket")
    actions = [run_sync_now]


admin.site.register(Agency)
admin.site.register(Agent)
admin.site.register(ListingChange)
admin.site.register(MarketDailySnapshot)
