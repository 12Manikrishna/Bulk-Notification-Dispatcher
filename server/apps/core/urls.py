from django.urls import path

from apps.core.views import (
 CampaignDetailAPIView,
 CampaignListCreateAPIView,
 health_check,
)
from apps.core.views import (
 CampaignCancelAPIView,
 CampaignSendAPIView,
 CampaignStatisticsAPIView,
)
from apps.core.views import (
 CampaignDetailAPIView,
 CampaignListCreateAPIView,
 campaign_dashboard,
 health_check,
)
from apps.core.views import (
 CampaignDetailAPIView,
 CampaignListCreateAPIView,
 RecipientImportDetailAPIView,
 RecipientImportListCreateAPIView,
 RecipientListAPIView,
 RejectedRowListAPIView,
 campaign_dashboard,
 health_check,
)

app_name = "core"


urlpatterns = [
 path(
 "",
 campaign_dashboard,
 name="campaign-dashboard",
 ),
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
 path(
 (
 "api/v1/campaigns/"
 "<uuid:campaign_id>/recipient-imports/"
 ),
 RecipientImportListCreateAPIView.as_view(),
 name="recipient-import-list-create",
),
path(
 (
 "api/v1/campaigns/"
 "<uuid:campaign_id>/recipient-imports/"
 "<uuid:import_id>/"
 ),
 RecipientImportDetailAPIView.as_view(),
 name="recipient-import-detail",
),
path(
 (
 "api/v1/campaigns/"
 "<uuid:campaign_id>/recipients/"
 ),
 RecipientListAPIView.as_view(),
 name="recipient-list",
),
path(
 (
 "api/v1/campaigns/"
 "<uuid:campaign_id>/rejected-rows/"
 ),
 RejectedRowListAPIView.as_view(),
 name="rejected-row-list",
),
path(
 (
 "api/v1/campaigns/"
 "<uuid:campaign_id>/send/"
 ),
 CampaignSendAPIView.as_view(),
 name="campaign-send",
),
path(
 (
 "api/v1/campaigns/"
 "<uuid:campaign_id>/cancel/"
 ),
 CampaignCancelAPIView.as_view(),
 name="campaign-cancel",
),
path(
 (
 "api/v1/campaigns/"
 "<uuid:campaign_id>/statistics/"
 ),
 CampaignStatisticsAPIView.as_view(),
 name="campaign-statistics",
),
]