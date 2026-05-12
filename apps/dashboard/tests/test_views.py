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


def test_robots_txt_disallows_all_crawlers(client):
    response = client.get("/robots.txt")

    assert response.status_code == 200
    assert response["content-type"] == "text/plain"
    assert response.content == b"User-agent: *\nDisallow: /\n"
    assert response["X-Robots-Tag"] == "noindex, nofollow, noarchive, nosnippet"


@pytest.mark.django_db
def test_login_page_sends_noindex_header(client):
    response = client.get(reverse("login"))

    assert response.status_code == 200
    assert response["X-Robots-Tag"] == "noindex, nofollow, noarchive, nosnippet"
    assert b'<meta name="robots" content="noindex,nofollow,noarchive,nosnippet">' in response.content
