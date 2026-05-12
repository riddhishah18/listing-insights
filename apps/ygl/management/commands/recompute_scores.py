from django.core.management.base import BaseCommand

from apps.ygl.completeness import compute_completeness
from apps.ygl.models import Listing


class Command(BaseCommand):
    help = "Recompute completeness scores for all listings."

    def handle(self, *args, **options) -> None:
        count = 0
        for listing in Listing.objects.iterator():
            listing.completeness_score = compute_completeness(listing)
            listing.save(update_fields=["completeness_score", "updated_at"])
            count += 1
        self.stdout.write(self.style.SUCCESS(f"Recomputed {count} listings"))
