from typing import Any

from django.db import transaction

from apps.core.enums import CampaignStatus
from apps.core.exceptions import (
    CampaignNotDeletable,
    CampaignNotEditable,
    CampaignNotFound,
)
from apps.core.models import Campaign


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