from apps.core.exceptions import CampaignNotFound
from apps.core.models import Campaign
from apps.core.exceptions import RecipientImportNotFound
from apps.core.models import (
 Recipient,
 RecipientImport,
 RejectedRow,
)
from django.db.models import Count, Q

from apps.core.enums import RecipientStatus

def campaign_list(
    *,
    status: str | None = None,
):
    """
    Return campaigns, optionally filtered by lifecycle status.
    """

    queryset = Campaign.objects.all()

    if status is not None:
        queryset = queryset.filter(status=status)

    return queryset.order_by("-created_at")


def campaign_get(*, campaign_id) -> Campaign:
    """Return one campaign or raise a domain-friendly exception."""

    try:
        return Campaign.objects.get(id=campaign_id)
    except Campaign.DoesNotExist as exc:
        raise CampaignNotFound(campaign_id) from exc

def recipient_import_list(
    *,
    campaign_id,
    status: str | None = None,
):
    """Return recipient imports for one campaign."""

    queryset = RecipientImport.objects.filter(
        campaign_id=campaign_id,
    )

    if status is not None:
        queryset = queryset.filter(status=status)

    return queryset.order_by("-created_at")


def recipient_import_get(
    *,
    campaign_id,
    import_id,
) -> RecipientImport:
    """Return one campaign import or raise a domain error."""

    try:
        return RecipientImport.objects.get(
            id=import_id,
            campaign_id=campaign_id,
        )
    except RecipientImport.DoesNotExist as exc:
        raise RecipientImportNotFound(import_id) from exc


def recipient_list(
    *,
    campaign_id,
    status: str | None = None,
    email: str | None = None,
):
    """Return accepted recipients for a campaign."""

    queryset = Recipient.objects.filter(
        campaign_id=campaign_id,
    )

    if status is not None:
        queryset = queryset.filter(status=status)

    if email is not None:
        queryset = queryset.filter(
            email__icontains=email.strip(),
        )

    return queryset.order_by("created_at")


def rejected_row_list(
    *,
    campaign_id,
    import_id=None,
):
    """Return rejected rows for a campaign."""

    queryset = RejectedRow.objects.filter(
        campaign_id=campaign_id,
    )

    if import_id is not None:
        queryset = queryset.filter(
            recipient_import_id=import_id,
        )

    return queryset.order_by(
        "recipient_import_id",
        "row_number",
    )
def campaign_delivery_statistics(
    *,
    campaign_id,
):
    """Return campaign-level delivery counts."""

    campaign = campaign_get(
        campaign_id=campaign_id,
    )

    counts = (
        Recipient.objects
        .filter(campaign_id=campaign_id)
        .aggregate(
            total=Count("id"),
            pending=Count(
                "id",
                filter=Q(
                    status=RecipientStatus.PENDING,
                ),
            ),
            sent=Count(
                "id",
                filter=Q(
                    status=RecipientStatus.SENT,
                ),
            ),
            failed=Count(
                "id",
                filter=Q(
                    status=RecipientStatus.FAILED,
                ),
            ),
        )
    )

    total = counts["total"] or 0
    sent = counts["sent"] or 0
    failed = counts["failed"] or 0
    processed = sent + failed

    completion_percentage = (
        round((processed / total) * 100, 2)
        if total
        else 0
    )

    return {
        "campaign_id": str(campaign.id),
        "campaign_name": campaign.name,
        "campaign_status": campaign.status,
        "total": total,
        "pending": counts["pending"] or 0,
        "sent": sent,
        "failed": failed,
        "processed": processed,
        "completion_percentage": completion_percentage,
        "started_at": campaign.started_at,
        "completed_at": campaign.completed_at,
        "failed_at": campaign.failed_at,
        "cancelled_at": campaign.cancelled_at,
        "failure_reason": campaign.failure_reason,
    }
