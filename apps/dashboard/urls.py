from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("overview/", views.overview, name="overview"),
    path("mls-agents/", views.mls_agents, name="mls_agents"),
    path("stalest/", views.stalest, name="stalest"),
    path("stalest/<int:listing_id>/", views.listing_detail_modal, name="listing_detail_modal"),
]
