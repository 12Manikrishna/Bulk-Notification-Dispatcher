from django.test import SimpleTestCase

from apps.core.serializer import (
    CampaignCreateSerializer,
    CampaignListQuerySerializer,
    CampaignUpdateSerializer,
)


class CampaignCreateSerializerTests(SimpleTestCase):
    def test_valid_campaign_data_is_accepted(self):
        serializer = CampaignCreateSerializer(
            data={
                "name": "Welcome Campaign",
                "subject": "Welcome, {{first_name}}",
                "body_template": "Hello {{first_name}}.",
            }
        )

        self.assertTrue(serializer.is_valid())
        self.assertEqual(
            serializer.validated_data["name"],
            "Welcome Campaign",
        )

    def test_name_is_required(self):
        serializer = CampaignCreateSerializer(
            data={
                "subject": "Welcome",
                "body_template": "Hello.",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("name", serializer.errors)

    def test_subject_is_required(self):
        serializer = CampaignCreateSerializer(
            data={
                "name": "Welcome Campaign",
                "body_template": "Hello.",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("subject", serializer.errors)

    def test_body_template_is_required(self):
        serializer = CampaignCreateSerializer(
            data={
                "name": "Welcome Campaign",
                "subject": "Welcome",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("body_template", serializer.errors)

    def test_blank_name_is_rejected(self):
        serializer = CampaignCreateSerializer(
            data={
                "name": " ",
                "subject": "Welcome",
                "body_template": "Hello.",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("name", serializer.errors)

    def test_blank_subject_is_rejected(self):
        serializer = CampaignCreateSerializer(
            data={
                "name": "Welcome Campaign",
                "subject": "",
                "body_template": "Hello.",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("subject", serializer.errors)

    def test_blank_body_template_is_rejected(self):
        serializer = CampaignCreateSerializer(
            data={
                "name": "Welcome Campaign",
                "subject": "Welcome",
                "body_template": " ",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("body_template", serializer.errors)


class CampaignUpdateSerializerTests(SimpleTestCase):
    def test_partial_update_is_valid(self):
        serializer = CampaignUpdateSerializer(
            data={
                "subject": "Updated subject",
            },
            partial=True,
        )

        self.assertTrue(serializer.is_valid())

    def test_empty_update_is_rejected(self):
        serializer = CampaignUpdateSerializer(
            data={},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn(
            "non_field_errors",
            serializer.errors,
        )

    def test_blank_update_value_is_rejected(self):
        serializer = CampaignUpdateSerializer(
            data={
                "name": " ",
            },
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("name", serializer.errors)


class CampaignListQuerySerializerTests(SimpleTestCase):
    def test_valid_status_is_accepted(self):
        serializer = CampaignListQuerySerializer(
            data={
                "status": "draft",
            }
        )

        self.assertTrue(serializer.is_valid())

    def test_invalid_status_is_rejected(self):
        serializer = CampaignListQuerySerializer(
            data={
                "status": "unknown",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("status", serializer.errors)