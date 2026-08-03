from django.urls import path

from apps.core.views import (
 CampaignDetailAPIView,
 CampaignListCreateAPIView,
 health_check,
)


app_name = "core"


urlpatterns = [
 path(
 "health/",
 health_check,
 name="health",
 ),
 path(
 "api/v1/campaigns/",
 CampaignListCreateAPIView.as_view(),
 name="campaign-list-create",
 ),
 path(
 "api/v1/campaigns/<uuid:campaign_id>/",
 CampaignDetailAPIView.as_view(),
 name="campaign-detail",
 ),
]