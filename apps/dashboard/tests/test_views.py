import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_dashboard_requires_login(client):
    assert client.get(reverse("dashboard:overview")).status_code == 302


@pytest.mark.django_db
def test_tabs_render_for_authenticated_user(client, django_user_model):
    user = django_user_model.objects.create_user(username="riddhi", password="pw")
    client.force_login(user)
    for name in ["dashboard:overview", "dashboard:mls_agents", "dashboard:stalest"]:
        assert client.get(reverse(name)).status_code == 200
