from django.core.management.base import BaseCommand

from apps.ygl.sync import run_sync


class Command(BaseCommand):
    help = "Run a full Roombae Insights sync synchronously."

    def handle(self, *args, **options) -> None:
        sync_run_id = run_sync(triggered_by="manual")
        self.stdout.write(self.style.SUCCESS(f"Completed SyncRun {sync_run_id}"))
