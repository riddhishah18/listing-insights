import os

from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "listing_insights.settings")

app = Celery("listing_insights")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

SYNC_HOURS_UTC = [int(h.strip()) for h in os.getenv("SYNC_HOURS_UTC", "10,22").split(",") if h.strip()]
app.conf.beat_schedule = {
    f"ygl-sync-{hour:02d}": {
        "task": "apps.ygl.tasks.run_full_sync",
        "schedule": crontab(hour=hour, minute=0),
    }
    for hour in SYNC_HOURS_UTC
}
