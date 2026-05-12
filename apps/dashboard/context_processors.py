from django.conf import settings

from apps.ygl.models import SyncRun


def feature_flags(request):
    return {"SHOW_AGENT_CONTACT_INFO": settings.SHOW_AGENT_CONTACT_INFO}


def last_sync(request):
    return {"last_successful_sync": SyncRun.objects.filter(status=SyncRun.Status.SUCCESS).order_by("-completed_at").first()}
