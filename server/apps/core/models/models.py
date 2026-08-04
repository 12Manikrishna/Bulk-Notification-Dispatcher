import uuid
from pathlib import Path

from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone

from apps.core.enums import (
    CAMPAIGN_STATUS_TRANSITIONS,
    CampaignStatus,
    DeliveryAttemptStatus,
    RecipientImportStatus,
    RecipientStatus,
)
from apps.core.exceptions import InvalidCampaignTransition


def recipient_import_upload_path(
    instance: "RecipientImport",
    filename: str,
) -> str:
    """
    Build a campaign-specific storage path for an uploaded CSV.

    Example:
    campaigns/<campaign-id>/imports/<import-id>/recipients.csv
    """

    safe_filename = Path(filename).name

    return (
        f"campaigns/{instance.campaign_id}/"
        f"imports/{instance.id}/{safe_filename}"
    )


class Campaign(models.Model):
    """
    A marketing campaign containing an email subject and body template.

    Campaigns begin in draft and move through a controlled lifecycle.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    name = models.CharField(
        max_length=255,
    )
    subject = models.CharField(
        max_length=255,
    )
    body_template = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=CampaignStatus.choices,
        default=CampaignStatus.DRAFT,
        db_index=True,
    )

    started_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    failed_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    failure_reason = models.TextField(
        blank=True,
        default="",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["status", "created_at"],
                name="campaign_status_created_idx",
            ),
        ]

    def __str__(self) -> str:
        return self.name

    def can_transition_to(self, target_status: str) -> bool:
        """
        Return True when the requested status transition is allowed.

        This method does not modify the campaign.
        """

        try:
            current_status = CampaignStatus(self.status)
            normalized_target = CampaignStatus(target_status)
        except ValueError:
            return False

        allowed_statuses = CAMPAIGN_STATUS_TRANSITIONS.get(
            current_status,
            frozenset(),
        )

        return normalized_target in allowed_statuses

    def transition_to(
        self,
        target_status: str,
        *,
        failure_reason: str = "",
    ) -> None:
        """
        Move the campaign to another status after validating the transition.

        This method updates the model in memory. The service layer will call
        save() while holding a database row lock.
        """

        try:
            current_status = CampaignStatus(self.status)
            normalized_target = CampaignStatus(target_status)
        except ValueError as exc:
            raise InvalidCampaignTransition(
                current_status=str(self.status),
                target_status=str(target_status),
            ) from exc

        if not self.can_transition_to(normalized_target):
            raise InvalidCampaignTransition(
                current_status=current_status.value,
                target_status=normalized_target.value,
            )

        current_time = timezone.now()

        if normalized_target == CampaignStatus.SENDING:
            self.started_at = current_time

        elif normalized_target == CampaignStatus.COMPLETED:
            self.completed_at = current_time

        elif normalized_target == CampaignStatus.FAILED:
            self.failed_at = current_time
            self.failure_reason = failure_reason

        elif normalized_target == CampaignStatus.CANCELLED:
            self.cancelled_at = current_time

        self.status = normalized_target.value


class RecipientImport(models.Model):
    """
    Represents one uploaded recipient CSV file.

    The HTTP request creates this record quickly and a Celery task processes
    the uploaded file asynchronously.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    campaign = models.ForeignKey(
        Campaign,
        related_name="recipient_imports",
        on_delete=models.CASCADE,
    )
    uploaded_file = models.FileField(
    upload_to=recipient_import_upload_path,
    max_length=500,
    )
    original_filename = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )
    status = models.CharField(
        max_length=20,
        choices=RecipientImportStatus.choices,
        default=RecipientImportStatus.PENDING,
        db_index=True,
    )

    total_rows = models.PositiveIntegerField(
        default=0,
    )
    accepted_rows = models.PositiveIntegerField(
        default=0,
    )
    rejected_rows = models.PositiveIntegerField(
        default=0,
    )
    processing_error = models.TextField(
        blank=True,
        default="",
    )

    started_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["campaign", "status"],
                name="import_campaign_status_idx",
            ),
        ]

    def __str__(self) -> str:
        return (
            f"Import {self.id} for campaign "
            f"{self.campaign_id}"
        )


class Recipient(models.Model):
    """
    A valid and unique recipient belonging to a campaign.

    Additional CSV columns are stored in variables and later used during
    template substitution.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    campaign = models.ForeignKey(
        Campaign,
        related_name="recipients",
        on_delete=models.CASCADE,
    )
    recipient_import = models.ForeignKey(
        RecipientImport,
        related_name="recipients",
        on_delete=models.CASCADE,
    )

    email = models.EmailField(
        max_length=254,
    )
    variables = models.JSONField(
        default=dict,
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=RecipientStatus.choices,
        default=RecipientStatus.PENDING,
        db_index=True,
    )
    attempt_count = models.PositiveIntegerField(
        default=0,
    )
    last_attempt_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    error_message = models.TextField(
        blank=True,
        default="",
    )
    sent_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                "campaign",
                name="unique_recipient_email_campaign_ci",
            ),
        ]
        indexes = [
            models.Index(
                fields=["campaign", "status"],
                name="recipient_campaign_status_idx",
            ),
            models.Index(
                fields=["campaign", "email"],
                name="recipient_campaign_email_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.email} — {self.campaign.name}"


class RejectedRow(models.Model):
    """
    A CSV row that could not be accepted as a recipient.

    The original row and rejection reason are retained for reporting.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    campaign = models.ForeignKey(
        Campaign,
        related_name="rejected_rows",
        on_delete=models.CASCADE,
    )
    recipient_import = models.ForeignKey(
    RecipientImport,
    related_name="rejected_row_records",
    on_delete=models.CASCADE,
    )

    row_number = models.PositiveIntegerField()
    original_data = models.JSONField(
        default=dict,
    )
    rejection_reason = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["row_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["recipient_import", "row_number"],
                name="unique_rejected_row_per_import",
            ),
        ]
        indexes = [
            models.Index(
                fields=["recipient_import", "row_number"],
                name="rejected_import_row_idx",
            ),
        ]

    def __str__(self) -> str:
        return (
            f"Rejected row {self.row_number} "
            f"from import {self.recipient_import_id}"
        )


class DeliveryAttempt(models.Model):
    """
    Records the result of an individual SMTP delivery attempt.

    A recipient may have multiple attempts because SMTP failures are retried.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    recipient = models.ForeignKey(
        Recipient,
        related_name="delivery_attempts",
        on_delete=models.CASCADE,
    )

    attempt_number = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20,
        choices=DeliveryAttemptStatus.choices,
    )
    error_message = models.TextField(
        blank=True,
        default="",
    )
    attempted_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["attempt_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["recipient", "attempt_number"],
                name="unique_attempt_number_per_recipient",
            ),
        ]
        indexes = [
            models.Index(
                fields=["recipient", "attempt_number"],
                name="attempt_recipient_number_idx",
            ),
        ]

    def __str__(self) -> str:
        return (
            f"Attempt {self.attempt_number} "
            f"for {self.recipient.email}"
        )