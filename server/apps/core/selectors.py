from apps.core.exceptions import CampaignNotFound
from apps.core.models import Campaign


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