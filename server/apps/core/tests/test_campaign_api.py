from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.enums import CampaignStatus
from apps.core.models import Campaign


class CampaignAPITests(APITestCase):
    def create_campaign(
        self,
        *,
        name: str = "Test Campaign",
    ) -> Campaign:
        return Campaign.objects.create(
            name=name,
            subject="Hello {{first_name}}",
            body_template="Welcome, {{first_name}}.",
        )

    def test_create_campaign(self):
        url = reverse("core:campaign-list-create")

        response = self.client.post(
            url,
            {
                "name": "August Campaign",
                "subject": "Hello {{first_name}}",
                "body_template": "Welcome, {{first_name}}.",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertTrue(response.data["success"])
        self.assertIsNone(response.data["error"])
        self.assertEqual(
            response.data["data"]["status"],
            CampaignStatus.DRAFT,
        )
        self.assertTrue(
            Campaign.objects.filter(
                name="August Campaign"
            ).exists()
        )

    def test_create_campaign_validation_error_uses_envelope(self):
        url = reverse("core:campaign-list-create")

        response = self.client.post(
            url,
            {
                "subject": "Missing name",
                "body_template": "Hello.",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertFalse(response.data["success"])
        self.assertEqual(
            response.data["error"]["code"],
            "VALIDATION_ERROR",
        )
        self.assertIn(
            "name",
            response.data["error"]["details"],
        )

    def test_list_campaigns_is_paginated(self):
        self.create_campaign(name="Campaign One")
        self.create_campaign(name="Campaign Two")

        url = reverse("core:campaign-list-create")
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertTrue(response.data["success"])
        self.assertEqual(
            response.data["meta"]["count"],
            2,
        )
        self.assertEqual(
            len(response.data["data"]),
            2,
        )

    def test_list_campaigns_can_filter_by_status(self):
        draft_campaign = self.create_campaign(
            name="Draft Campaign"
        )
        sending_campaign = self.create_campaign(
            name="Sending Campaign"
        )

        sending_campaign.transition_to(
            CampaignStatus.SENDING
        )
        sending_campaign.save()

        url = reverse("core:campaign-list-create")

        response = self.client.get(
            url,
            {
                "status": CampaignStatus.DRAFT,
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            response.data["meta"]["count"],
            1,
        )
        self.assertEqual(
            response.data["data"][0]["id"],
            str(draft_campaign.id),
        )

    def test_invalid_status_filter_is_rejected(self):
        url = reverse("core:campaign-list-create")

        response = self.client.get(
            url,
            {
                "status": "unknown",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            response.data["error"]["code"],
            "VALIDATION_ERROR",
        )

    def test_retrieve_campaign(self):
        campaign = self.create_campaign()

        url = reverse(
            "core:campaign-detail",
            kwargs={
                "campaign_id": campaign.id,
            },
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            response.data["data"]["id"],
            str(campaign.id),
        )

    def test_retrieve_missing_campaign_returns_json_error(self):
        url = reverse(
            "core:campaign-detail",
            kwargs={
                "campaign_id": (
                    "00000000-0000-0000-0000-000000000000"
                ),
            },
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertFalse(response.data["success"])
        self.assertEqual(
            response.data["error"]["code"],
            "CAMPAIGN_NOT_FOUND",
        )

    def test_update_draft_campaign(self):
        campaign = self.create_campaign()

        url = reverse(
            "core:campaign-detail",
            kwargs={
                "campaign_id": campaign.id,
            },
        )

        response = self.client.patch(
            url,
            {
                "subject": "Updated subject",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        campaign.refresh_from_db()

        self.assertEqual(
            campaign.subject,
            "Updated subject",
        )

    def test_update_non_draft_campaign_is_rejected(self):
        campaign = self.create_campaign()

        campaign.transition_to(CampaignStatus.SENDING)
        campaign.save()

        url = reverse(
            "core:campaign-detail",
            kwargs={
                "campaign_id": campaign.id,
            },
        )

        response = self.client.patch(
            url,
            {
                "name": "Rejected update",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )
        self.assertEqual(
            response.data["error"]["code"],
            "CAMPAIGN_NOT_EDITABLE",
        )

        campaign.refresh_from_db()

        self.assertEqual(
            campaign.name,
            "Test Campaign",
        )

    def test_delete_draft_campaign(self):
        campaign = self.create_campaign()

        url = reverse(
            "core:campaign-detail",
            kwargs={
                "campaign_id": campaign.id,
            },
        )

        response = self.client.delete(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertTrue(
            response.data["data"]["deleted"]
        )
        self.assertFalse(
            Campaign.objects.filter(
                id=campaign.id
            ).exists()
        )

    def test_delete_non_draft_campaign_is_rejected(self):
        campaign = self.create_campaign()

        campaign.transition_to(CampaignStatus.SENDING)
        campaign.save()

        url = reverse(
            "core:campaign-detail",
            kwargs={
                "campaign_id": campaign.id,
            },
        )

        response = self.client.delete(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )
        self.assertEqual(
            response.data["error"]["code"],
            "CAMPAIGN_NOT_DELETABLE",
        )
        self.assertTrue(
            Campaign.objects.filter(
                id=campaign.id
            ).exists()
        )