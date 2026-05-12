from celery import shared_task

from .sync import run_sync


@shared_task(bind=True, max_retries=3, default_retry_delay=600)
def run_full_sync(self, triggered_by: str = "schedule") -> int:
    try:
        return run_sync(triggered_by=triggered_by)
    except Exception as exc:
        raise self.retry(exc=exc)
