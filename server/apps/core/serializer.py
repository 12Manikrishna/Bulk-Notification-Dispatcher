from rest_framework import serializers

from apps.core.enums import CampaignStatus
from apps.core.models import Campaign


class CampaignCreateSerializer(serializers.ModelSerializer):
    """Validate campaign creation requests."""

    class Meta:
        model = Campaign
        fields = (
            "name",
            "subject",
            "body_template",
        )
        extra_kwargs = {
            "name": {
                "required": True,
                "allow_blank": False,
                "trim_whitespace": True,
            },
            "subject": {
                "required": True,
                "allow_blank": False,
                "trim_whitespace": True,
            },
            "body_template": {
                "required": True,
                "allow_blank": False,
                "trim_whitespace": True,
            },
        }


class CampaignUpdateSerializer(serializers.ModelSerializer):
    """
    Validate editable campaign fields.

    Campaign status is deliberately excluded so clients cannot manually
    change the lifecycle using the update endpoint.
    """

    class Meta:
        model = Campaign
        fields = (
            "name",
            "subject",
            "body_template",
        )
        extra_kwargs = {
            "name": {
                "required": False,
                "allow_blank": False,
                "trim_whitespace": True,
            },
            "subject": {
                "required": False,
                "allow_blank": False,
                "trim_whitespace": True,
            },
            "body_template": {
                "required": False,
                "allow_blank": False,
                "trim_whitespace": True,
            },
        }

    def validate(self, attributes):
        if not attributes:
            raise serializers.ValidationError(
                "At least one editable field must be provided."
            )

        return attributes


class CampaignReadSerializer(serializers.ModelSerializer):
    """Serialize campaign response data."""

    class Meta:
        model = Campaign
        fields = (
            "id",
            "name",
            "subject",
            "body_template",
            "status",
            "started_at",
            "completed_at",
            "failed_at",
            "cancelled_at",
            "failure_reason",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class CampaignListQuerySerializer(serializers.Serializer):
    """Validate campaign list query parameters."""

    status = serializers.ChoiceField(
        choices=CampaignStatus.choices,
        required=False,
    )