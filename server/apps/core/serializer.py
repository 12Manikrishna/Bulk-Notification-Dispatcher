from rest_framework import serializers

from apps.core.csv_utils import validate_csv_upload
from apps.core.enums import (
    CampaignStatus,
    RecipientImportStatus,
    RecipientStatus,
)
from apps.core.exceptions import InvalidCSVUpload
from apps.core.models import (
    Campaign,
    Recipient,
    RecipientImport,
    RejectedRow,
)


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
    change the campaign lifecycle using the update endpoint.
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
    """Validate campaign-list query parameters."""

    status = serializers.ChoiceField(
        choices=CampaignStatus.choices,
        required=False,
    )


class RecipientImportUploadSerializer(serializers.Serializer):
    """Validate a recipient CSV upload request."""

    file = serializers.FileField(
        required=True,
        allow_empty_file=False,
    )

    def validate_file(self, uploaded_file):
        try:
            validate_csv_upload(uploaded_file)
        except InvalidCSVUpload as exc:
            raise serializers.ValidationError(
                exc.message
            ) from exc

        return uploaded_file


class RecipientImportReadSerializer(serializers.ModelSerializer):
    """Serialize recipient-import progress and results."""

    class Meta:
        model = RecipientImport
        fields = (
            "id",
            "campaign",
            "original_filename",
            "status",
            "total_rows",
            "accepted_rows",
            "rejected_rows",
            "processing_error",
            "started_at",
            "completed_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class RecipientReadSerializer(serializers.ModelSerializer):
    """Serialize an accepted campaign recipient."""

    class Meta:
        model = Recipient
        fields = (
            "id",
            "email",
            "variables",
            "status",
            "attempt_count",
            "last_attempt_at",
            "error_message",
            "sent_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class RejectedRowReadSerializer(serializers.ModelSerializer):
    """Serialize an invalid CSV row."""

    import_id = serializers.UUIDField(
        source="recipient_import_id",
        read_only=True,
    )

    class Meta:
        model = RejectedRow
        fields = (
            "id",
            "import_id",
            "row_number",
            "original_data",
            "rejection_reason",
            "created_at",
        )
        read_only_fields = fields


class RecipientListQuerySerializer(serializers.Serializer):
    """Validate recipient-list query parameters."""

    status = serializers.ChoiceField(
        choices=RecipientStatus.choices,
        required=False,
    )

    email = serializers.CharField(
        required=False,
        allow_blank=False,
        max_length=254,
    )


class RejectedRowListQuerySerializer(serializers.Serializer):
    """Validate rejected-row-list query parameters."""

    import_id = serializers.UUIDField(
        required=False,
    )


class RecipientImportListQuerySerializer(serializers.Serializer):
    """Validate recipient-import-list query parameters."""

    status = serializers.ChoiceField(
        choices=RecipientImportStatus.choices,
        required=False,
    )

class CampaignDeliveryStatisticsSerializer(
    serializers.Serializer
):
    """Serialize campaign delivery statistics."""

    campaign_id = serializers.UUIDField(
        read_only=True,
    )

    campaign_name = serializers.CharField(
        read_only=True,
    )

    campaign_status = serializers.CharField(
        read_only=True,
    )

    total = serializers.IntegerField(
        read_only=True,
    )

    pending = serializers.IntegerField(
        read_only=True,
    )

    sent = serializers.IntegerField(
        read_only=True,
    )

    failed = serializers.IntegerField(
        read_only=True,
    )

    processed = serializers.IntegerField(
        read_only=True,
    )

    completion_percentage = serializers.FloatField(
        read_only=True,
    )

    started_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )

    completed_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )

    failed_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )

    cancelled_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )

    failure_reason = serializers.CharField(
        read_only=True,
        allow_blank=True,
    )