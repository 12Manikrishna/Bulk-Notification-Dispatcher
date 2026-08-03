from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.core.enums import (
    CampaignStatus,
    DeliveryAttemptStatus,
    RecipientImportStatus,
    RecipientStatus,
)
from apps.core.exceptions import InvalidCampaignTransition
from apps.core.models import (
    Campaign,
    DeliveryAttempt,
    Recipient,
    RecipientImport,
    RejectedRow,
)


class CampaignModelTests(TestCase):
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

    def test_campaign_defaults_to_draft(self):
        campaign = self.create_campaign()

        self.assertEqual(
            campaign.status,
            CampaignStatus.DRAFT,
        )
        self.assertIsNone(campaign.started_at)
        self.assertIsNone(campaign.completed_at)
        self.assertIsNone(campaign.failed_at)
        self.assertIsNone(campaign.cancelled_at)

    def test_campaign_can_transition_from_draft_to_sending(self):
        campaign = self.create_campaign()

        campaign.transition_to(CampaignStatus.SENDING)

        self.assertEqual(
            campaign.status,
            CampaignStatus.SENDING,
        )
        self.assertIsNotNone(campaign.started_at)

    def test_campaign_can_transition_from_sending_to_completed(self):
        campaign = self.create_campaign()

        campaign.transition_to(CampaignStatus.SENDING)
        campaign.transition_to(CampaignStatus.COMPLETED)

        self.assertEqual(
            campaign.status,
            CampaignStatus.COMPLETED,
        )
        self.assertIsNotNone(campaign.completed_at)

    def test_campaign_can_transition_from_sending_to_cancelled(self):
        campaign = self.create_campaign()

        campaign.transition_to(CampaignStatus.SENDING)
        campaign.transition_to(CampaignStatus.CANCELLED)

        self.assertEqual(
            campaign.status,
            CampaignStatus.CANCELLED,
        )
        self.assertIsNotNone(campaign.cancelled_at)

    def test_campaign_can_transition_from_sending_to_failed(self):
        campaign = self.create_campaign()

        campaign.transition_to(CampaignStatus.SENDING)
        campaign.transition_to(
            CampaignStatus.FAILED,
            failure_reason="Unexpected worker failure.",
        )

        self.assertEqual(
            campaign.status,
            CampaignStatus.FAILED,
        )
        self.assertIsNotNone(campaign.failed_at)
        self.assertEqual(
            campaign.failure_reason,
            "Unexpected worker failure.",
        )

    def test_campaign_rejects_invalid_transition(self):
        campaign = self.create_campaign()

        with self.assertRaises(InvalidCampaignTransition):
            campaign.transition_to(
                CampaignStatus.COMPLETED,
            )


class RelatedModelTests(TestCase):
    def setUp(self):
        self.campaign = Campaign.objects.create(
            name="Test Campaign",
            subject="Hello {{first_name}}",
            body_template="Welcome, {{first_name}}.",
        )

        self.recipient_import = RecipientImport.objects.create(
            campaign=self.campaign,
            uploaded_file="campaigns/test/recipients.csv",
            original_filename="recipients.csv",
        )

    def create_recipient(
        self,
        *,
        email: str = "alice@example.com",
    ) -> Recipient:
        return Recipient.objects.create(
            campaign=self.campaign,
            recipient_import=self.recipient_import,
            email=email,
            variables={
                "first_name": "Alice",
                "company": "GALE",
            },
        )

    def test_recipient_import_defaults_to_pending(self):
        self.assertEqual(
            self.recipient_import.status,
            RecipientImportStatus.PENDING,
        )
        self.assertEqual(
            self.recipient_import.total_rows,
            0,
        )
        self.assertEqual(
            self.recipient_import.accepted_rows,
            0,
        )
        self.assertEqual(
            self.recipient_import.rejected_rows,
            0,
        )

    def test_recipient_defaults_to_pending(self):
        recipient = self.create_recipient()

        self.assertEqual(
            recipient.status,
            RecipientStatus.PENDING,
        )
        self.assertEqual(
            recipient.attempt_count,
            0,
        )
        self.assertIsNone(recipient.last_attempt_at)
        self.assertIsNone(recipient.sent_at)

    def test_email_is_unique_per_campaign_case_insensitively(self):
        self.create_recipient(
            email="Alice@Example.com",
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_recipient(
                    email="alice@example.com",
                )

    def test_same_email_can_exist_in_different_campaigns(self):
        self.create_recipient(
            email="alice@example.com",
        )

        second_campaign = Campaign.objects.create(
            name="Second Campaign",
            subject="Another subject",
            body_template="Another body",
        )

        second_import = RecipientImport.objects.create(
            campaign=second_campaign,
            uploaded_file="campaigns/test/second.csv",
            original_filename="second.csv",
        )

        second_recipient = Recipient.objects.create(
            campaign=second_campaign,
            recipient_import=second_import,
            email="alice@example.com",
            variables={},
        )

        self.assertIsNotNone(second_recipient.id)

    def test_rejected_row_records_original_data_and_reason(self):
        rejected_row = RejectedRow.objects.create(
            campaign=self.campaign,
            recipient_import=self.recipient_import,
            row_number=4,
            original_data={
                "email": "invalid-email",
                "first_name": "Alice",
            },
            rejection_reason="Invalid email address.",
        )

        self.assertEqual(rejected_row.row_number, 4)
        self.assertEqual(
            rejected_row.original_data["email"],
            "invalid-email",
        )
        self.assertEqual(
            rejected_row.rejection_reason,
            "Invalid email address.",
        )

    def test_rejected_row_number_is_unique_per_import(self):
        RejectedRow.objects.create(
            campaign=self.campaign,
            recipient_import=self.recipient_import,
            row_number=4,
            original_data={"email": ""},
            rejection_reason="Email is required.",
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                RejectedRow.objects.create(
                    campaign=self.campaign,
                    recipient_import=self.recipient_import,
                    row_number=4,
                    original_data={"email": "invalid"},
                    rejection_reason="Invalid email address.",
                )

    def test_delivery_attempt_number_is_unique_per_recipient(self):
        recipient = self.create_recipient()

        DeliveryAttempt.objects.create(
            recipient=recipient,
            attempt_number=1,
            status=DeliveryAttemptStatus.FAILED,
            error_message="SMTP connection failed.",
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                DeliveryAttempt.objects.create(
                    recipient=recipient,
                    attempt_number=1,
                    status=DeliveryAttemptStatus.SUCCEEDED,
                )

    def test_deleting_campaign_cascades_related_records(self):
        recipient = self.create_recipient()

        rejected_row = RejectedRow.objects.create(
            campaign=self.campaign,
            recipient_import=self.recipient_import,
            row_number=3,
            original_data={"email": "invalid"},
            rejection_reason="Invalid email address.",
        )

        delivery_attempt = DeliveryAttempt.objects.create(
            recipient=recipient,
            attempt_number=1,
            status=DeliveryAttemptStatus.FAILED,
            error_message="SMTP connection failed.",
        )

        campaign_id = self.campaign.id
        import_id = self.recipient_import.id
        recipient_id = recipient.id
        rejected_row_id = rejected_row.id
        delivery_attempt_id = delivery_attempt.id

        self.campaign.delete()

        self.assertFalse(
            Campaign.objects.filter(id=campaign_id).exists()
        )
        self.assertFalse(
            RecipientImport.objects.filter(id=import_id).exists()
        )
        self.assertFalse(
            Recipient.objects.filter(id=recipient_id).exists()
        )
        self.assertFalse(
            RejectedRow.objects.filter(
                id=rejected_row_id
            ).exists()
        )
        self.assertFalse(
            DeliveryAttempt.objects.filter(
                id=delivery_attempt_id
            ).exists()
        )