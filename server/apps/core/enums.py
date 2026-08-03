from django.db import models


class CampaignStatus(models.TextChoices):
    """Possible lifecycle states for a campaign."""

    DRAFT = "draft", "Draft"
    SENDING = "sending", "Sending"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"
    CANCELLED = "cancelled", "Cancelled"


class RecipientImportStatus(models.TextChoices):
    """Possible processing states for a CSV import."""

    PENDING = "pending", "Pending"
    PROCESSING = "processing", "Processing"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class RecipientStatus(models.TextChoices):
    """Possible delivery states for a recipient."""

    PENDING = "pending", "Pending"
    SENT = "sent", "Sent"
    FAILED = "failed", "Failed"


class DeliveryAttemptStatus(models.TextChoices):
    """Possible results of an individual delivery attempt."""

    SUCCEEDED = "succeeded", "Succeeded"
    FAILED = "failed", "Failed"


CAMPAIGN_STATUS_TRANSITIONS = {
    CampaignStatus.DRAFT: frozenset(
        {
            CampaignStatus.SENDING,
        }
    ),
    CampaignStatus.SENDING: frozenset(
        {
            CampaignStatus.COMPLETED,
            CampaignStatus.FAILED,
            CampaignStatus.CANCELLED,
        }
    ),
    CampaignStatus.COMPLETED: frozenset(),
    CampaignStatus.FAILED: frozenset(),
    CampaignStatus.CANCELLED: frozenset(),
}