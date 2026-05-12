from django.contrib.postgres.indexes import GinIndex
from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SyncRun(models.Model):
    class Status(models.TextChoices):
        RUNNING = "running", "Running"
        SUCCESS = "success", "Success"
        PARTIAL = "partial", "Partial"
        FAILED = "failed", "Failed"

    class TriggeredBy(models.TextChoices):
        SCHEDULE = "schedule", "Schedule"
        MANUAL = "manual", "Manual"

    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices)
    listings_seen = models.PositiveIntegerField(default=0)
    listings_created = models.PositiveIntegerField(default=0)
    listings_updated = models.PositiveIntegerField(default=0)
    listings_marked_offmarket = models.PositiveIntegerField(default=0)
    total_changes_logged = models.PositiveIntegerField(default=0)
    pages_fetched = models.PositiveIntegerField(default=0)
    api_total_reported = models.PositiveIntegerField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    triggered_by = models.CharField(max_length=16, choices=TriggeredBy.choices)

    def __str__(self) -> str:
        return f"{self.started_at:%Y-%m-%d %H:%M} {self.status}"


class Agency(models.Model):
    agency_id = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=255, blank=True)
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.name or self.agency_id


class Agent(models.Model):
    listing_agent_id = models.CharField(max_length=64, unique=True)
    display_name = models.CharField(max_length=255, blank=True)
    office_name = models.CharField(max_length=255, blank=True)
    agency = models.ForeignKey(Agency, null=True, blank=True, on_delete=models.SET_NULL)
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.display_name or self.listing_agent_id


class Listing(TimeStampedModel):
    class Source(models.TextChoices):
        YGL = "YGL", "YGL"
        MLS = "MLS", "MLS"

    class SourceType(models.TextChoices):
        INTERNAL = "internal", "Internal"
        DATA_ENTRY_SERVICE = "data_entry_service", "Data Entry Service"
        PUBLIC_INFO = "public_info", "Public Info"
        DIRECT_POSTING = "direct_posting", "Direct Posting"
        MLS = "mls", "MLS"
        UNKNOWN = "unknown", "Unknown"

    class Status(models.TextChoices):
        ONMARKET = "ONMARKET", "On market"
        OFFMARKET = "OFFMARKET", "Off market"
        APP = "APP", "Application"
        INFERRED_OFFMARKET = "INFERRED_OFFMARKET", "Inferred off market"

    ygl_id = models.CharField(max_length=64, unique=True, db_index=True)
    external_id = models.CharField(max_length=128, blank=True)
    source = models.CharField(max_length=8, choices=Source.choices, default=Source.YGL)
    source_type = models.CharField(max_length=32, choices=SourceType.choices, default=SourceType.UNKNOWN)
    agency = models.ForeignKey(Agency, null=True, blank=True, on_delete=models.SET_NULL)
    agent = models.ForeignKey(Agent, null=True, blank=True, on_delete=models.SET_NULL)
    mls_agent_name = models.CharField(max_length=255, blank=True)
    mls_agent_phone = models.CharField(max_length=64, blank=True)
    mls_office_name = models.CharField(max_length=255, blank=True)
    mls_office_phone = models.CharField(max_length=64, blank=True)
    street_number = models.CharField(max_length=64, blank=True)
    street_name = models.CharField(max_length=255, blank=True)
    unit = models.CharField(max_length=64, blank=True)
    city = models.CharField(max_length=128, db_index=True)
    neighborhood = models.CharField(max_length=128, blank=True, db_index=True)
    state = models.CharField(max_length=2, default="MA")
    zip = models.CharField(max_length=10, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    building_type = models.CharField(max_length=128, blank=True)
    beds = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    bed_info = models.CharField(max_length=32, blank=True)
    baths = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    total_rooms = models.PositiveSmallIntegerField(null=True, blank=True)
    square_footage = models.PositiveIntegerField(null=True, blank=True)
    unit_level = models.CharField(max_length=64, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    fee = models.CharField(max_length=128, blank=True)
    fee_additional_info = models.TextField(blank=True)
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.ONMARKET)
    status_date = models.DateTimeField(null=True, blank=True, db_index=True)
    available_date = models.DateField(null=True, blank=True)
    pet = models.CharField(max_length=128, blank=True)
    student_policy = models.CharField(max_length=128, blank=True)
    laundry = models.CharField(max_length=128, blank=True)
    heat_source = models.CharField(max_length=128, blank=True)
    parking = models.JSONField(null=True, blank=True)
    rent_includes = models.JSONField(default=list, blank=True)
    title = models.TextField(blank=True)
    building_description = models.TextField(blank=True)
    unit_description = models.TextField(blank=True)
    features = models.JSONField(default=list, blank=True)
    unit_features = models.JSONField(default=list, blank=True)
    building_features = models.JSONField(default=list, blank=True)
    tags = models.JSONField(default=list, blank=True)
    photos = models.JSONField(default=list, blank=True)
    unit_photos = models.JSONField(default=list, blank=True)
    building_photos = models.JSONField(default=list, blank=True)
    photos_360 = models.JSONField(default=list, blank=True)
    virtual_tours = models.JSONField(default=list, blank=True)
    move_in_costs = models.JSONField(default=list, blank=True)
    additional_fees = models.JSONField(default=list, blank=True)
    create_date = models.DateTimeField(null=True, blank=True, db_index=True)
    update_date = models.DateTimeField(null=True, blank=True, db_index=True)
    current_cycle_started_at = models.DateTimeField(null=True, blank=True, db_index=True)
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_synced_at = models.DateTimeField(db_index=True)
    last_seen_in_sync = models.ForeignKey(SyncRun, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    completeness_score = models.PositiveSmallIntegerField(default=0)

    class Meta:
        indexes = [
            models.Index(fields=["status", "source_type", "neighborhood"], name="ygl_listing_status__726f94_idx"),
            models.Index(fields=["status", "last_synced_at"], name="ygl_listing_status__7bf973_idx"),
            models.Index(fields=["source_type", "create_date"], name="ygl_listing_source__9f092a_idx"),
            models.Index(fields=["status", "status_date"], name="ygl_listing_status__aa2c3e_idx"),
            GinIndex(fields=["features"], name="ygl_listing_feature_d63531_gin"),
            GinIndex(fields=["unit_features"], name="ygl_listing_unit_fe_74a4dc_gin"),
            GinIndex(fields=["building_features"], name="ygl_listing_buildin_53b440_gin"),
            GinIndex(fields=["tags"], name="ygl_listing_tags_51ffaf_gin"),
            GinIndex(fields=["rent_includes"], name="ygl_listing_rent_in_016821_gin"),
        ]

    def __str__(self) -> str:
        return self.ygl_id


class ListingChange(models.Model):
    class FieldName(models.TextChoices):
        STATUS = "status", "Status"
        PRICE = "price", "Price"
        FEE = "fee", "Fee"
        SOURCE_TYPE = "source_type", "Source type"

    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="changes")
    sync_run = models.ForeignKey(SyncRun, null=True, blank=True, on_delete=models.SET_NULL)
    field_name = models.CharField(max_length=32, choices=FieldName.choices)
    old_value = models.JSONField(null=True, blank=True)
    new_value = models.JSONField(null=True, blank=True)
    observed_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=["listing", "observed_at"], name="ygl_listing_listing_47092d_idx"),
            models.Index(fields=["field_name", "observed_at"], name="ygl_listing_field_n_c84482_idx"),
        ]


class MarketDailySnapshot(models.Model):
    snapshot_date = models.DateField(db_index=True)
    source_type = models.CharField(max_length=32, choices=Listing.SourceType.choices)
    neighborhood = models.CharField(max_length=128, blank=True)
    active_count = models.PositiveIntegerField(default=0)
    new_count = models.PositiveIntegerField(default=0)
    offmarket_count = models.PositiveIntegerField(default=0)
    price_drop_count = models.PositiveIntegerField(default=0)
    median_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    median_completeness = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        unique_together = ("snapshot_date", "source_type", "neighborhood")
