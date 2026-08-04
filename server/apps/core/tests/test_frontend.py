from django.test import TestCase
from django.urls import reverse


class CampaignDashboardTests(TestCase):
 def test_campaign_dashboard_returns_successfully(self):
    response = self.client.get(
    reverse("core:campaign-dashboard")
    )

    self.assertEqual(response.status_code, 200)

    self.assertTemplateUsed(
    response,
    "core/dashboard.html",
    )

 def test_campaign_dashboard_contains_campaign_heading(self):
    response = self.client.get(
    reverse("core:campaign-dashboard")
    )

    self.assertContains(
    response,
    "Campaigns",
    )

 def test_campaign_dashboard_sets_csrf_cookie(self):
    response = self.client.get(
    reverse("core:campaign-dashboard")
    )

    self.assertIn(
    "csrftoken",
    response.cookies,
    )