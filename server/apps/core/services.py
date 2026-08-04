from typing import Any
from pathlib import Path
from django.db import transaction
from django.utils import timezone
from apps.core.enums import (
CampaignStatus,
 RecipientImportStatus,
 RecipientStatus,
)
from apps.core.exceptions import (
 ActiveRecipientImportExists,
 CampaignNotDeletable,
 CampaignNotEditable,
 CampaignNotFound,
 CampaignNotImportable,
 CampaignHasNoPendingRecipients,
 CampaignImportStillActive,
 CampaignNotCancellable,
 CampaignNotSendable,
)
from apps.core.models import (
 Campaign,
 Recipient,
 RecipientImport,
)


def _get_locked_campaign(*, campaign_id) -> Campaign:
    """
    Retrieve and lock a campaign for a state-changing operation.

    select_for_update() prevents concurrent requests from modifying the
    same campaign at the same time.
    """

    try:
        return (
            Campaign.objects
            .select_for_update()
            .get(id=campaign_id)
        )
    except Campaign.DoesNotExist as exc:
        raise CampaignNotFound(campaign_id) from exc


def create_campaign(
    *,
    validated_data: dict[str, Any],
) -> Campaign:
    """Create a new draft campaign."""

    return Campaign.objects.create(**validated_data)


def update_campaign(
    *,
    campaign_id,
    validated_data: dict[str, Any],
) -> Campaign:
    """
    Update an existing campaign.

    Campaigns can be edited only while they are in draft.
    """

    with transaction.atomic():
        campaign = _get_locked_campaign(
            campaign_id=campaign_id,
        )

        if campaign.status != CampaignStatus.DRAFT:
            raise CampaignNotEditable(
                current_status=campaign.status,
            )

        for field_name, value in validated_data.items():
            setattr(campaign, field_name, value)

        campaign.save(
            update_fields=[
                *validated_data.keys(),
                "updated_at",
            ]
        )

    return campaign


def delete_campaign(*, campaign_id) -> str:
    """
    Delete a campaign and its related records.

    Campaigns can be deleted only while they are in draft.
    """

    with transaction.atomic():
        campaign = _get_locked_campaign(
            campaign_id=campaign_id,
        )

        if campaign.status != CampaignStatus.DRAFT:
            raise CampaignNotDeletable(
                current_status=campaign.status,
            )

        deleted_campaign_id = str(campaign.id)
        campaign.delete()

    return deleted_campaign_id
def create_recipient_import(
    *,
    campaign_id,
    uploaded_file,
) -> RecipientImport:
    """
    Save an uploaded CSV and enqueue asynchronous processing.

    The campaign is locked while the import operation is created so
    concurrent requests cannot both start an active import.
    """

    with transaction.atomic():
        campaign = _get_locked_campaign(
            campaign_id=campaign_id,
        )

        if campaign.status != CampaignStatus.DRAFT:
            raise CampaignNotImportable(
                current_status=campaign.status,
            )

        active_import = (
            RecipientImport.objects
            .filter(
                campaign=campaign,
                status__in=[
                    RecipientImportStatus.PENDING,
                    RecipientImportStatus.PROCESSING,
                ],
            )
            .order_by("-created_at")
            .first()
        )

        if active_import is not None:
            raise ActiveRecipientImportExists(
                import_id=active_import.id,
            )

        recipient_import = RecipientImport.objects.create(
            campaign=campaign,
            uploaded_file=uploaded_file,
            original_filename=Path(
                uploaded_file.name
            ).name,
        )

        import_id = str(recipient_import.id)

        def enqueue_import_task():
            from apps.core.tasks import (
                ingest_recipient_csv,
            )

            ingest_recipient_csv.delay(import_id)

        transaction.on_commit(enqueue_import_task)

        return recipient_import


def start_campaign_delivery(
    *,
    campaign_id,
) -> Campaign:
    """
    Change a draft campaign to sending and enqueue delivery.
    """

    with transaction.atomic():
        campaign = _get_locked_campaign(
            campaign_id=campaign_id,
        )

        if campaign.status != CampaignStatus.DRAFT:
            raise CampaignNotSendable(
                current_status=campaign.status,
            )

        active_import = (
            RecipientImport.objects
            .filter(
                campaign=campaign,
                status__in=[
                    RecipientImportStatus.PENDING,
                    RecipientImportStatus.PROCESSING,
                ],
            )
            .order_by("-created_at")
            .first()
        )

        if active_import is not None:
            raise CampaignImportStillActive(
                import_id=active_import.id,
            )

        has_pending_recipients = (
            Recipient.objects
            .filter(
                campaign=campaign,
                status=RecipientStatus.PENDING,
            )
            .exists()
        )

        if not has_pending_recipients:
            raise CampaignHasNoPendingRecipients()

        now = timezone.now()

        campaign.status = CampaignStatus.SENDING
        campaign.started_at = now
        campaign.completed_at = None
        campaign.failed_at = None
        campaign.cancelled_at = None
        campaign.failure_reason = ""

        campaign.save(
            update_fields=[
                "status",
                "started_at",
                "completed_at",
                "failed_at",
                "cancelled_at",
                "failure_reason",
                "updated_at",
            ],
        )

        campaign_id_string = str(campaign.id)

        def enqueue_delivery():
            from apps.core.tasks import (
                dispatch_campaign,
            )

            dispatch_campaign.delay(
                campaign_id_string,
            )

        transaction.on_commit(enqueue_delivery)

        return campaign


def cancel_campaign_delivery(
    *,
    campaign_id,
) -> Campaign:
    """Cancel a campaign that is currently sending."""

    with transaction.atomic():
        campaign = _get_locked_campaign(
            campaign_id=campaign_id,
        )

        if campaign.status != CampaignStatus.SENDING:
            raise CampaignNotCancellable(
                current_status=campaign.status,
            )

        campaign.status = CampaignStatus.CANCELLED
        campaign.cancelled_at = timezone.now()

        campaign.save(
            update_fields=[
                "status",
                "cancelled_at",
                "updated_at",
            ],
        )

        return campaign