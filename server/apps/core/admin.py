from django.contrib import admin

from apps.core.models import (
    Campaign,
    DeliveryAttempt,
    Recipient,
    RecipientImport,
    RejectedRow,
)


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "status",
        "created_at",
        "started_at",
        "completed_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "name",
        "subject",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
        "started_at",
        "completed_at",
        "failed_at",
        "cancelled_at",
    )


@admin.register(RecipientImport)
class RecipientImportAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "campaign",
        "status",
        "total_rows",
        "accepted_rows",
        "rejected_rows",
        "created_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "campaign__name",
        "original_filename",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
        "started_at",
        "completed_at",
    )

    raw_id_fields = (
        "campaign",
    )


@admin.register(Recipient)
class RecipientAdmin(admin.ModelAdmin):
    list_display = (
        "email",
        "campaign",
        "status",
        "attempt_count",
        "last_attempt_at",
        "sent_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "email",
        "campaign__name",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
        "last_attempt_at",
        "sent_at",
    )

    raw_id_fields = (
        "campaign",
        "recipient_import",
    )


@admin.register(RejectedRow)
class RejectedRowAdmin(admin.ModelAdmin):
    list_display = (
        "row_number",
        "campaign",
        "recipient_import",
        "rejection_reason",
        "created_at",
    )

    search_fields = (
        "campaign__name",
        "rejection_reason",
    )

    readonly_fields = (
        "id",
        "created_at",
    )

    raw_id_fields = (
        "campaign",
        "recipient_import",
    )


@admin.register(DeliveryAttempt)
class DeliveryAttemptAdmin(admin.ModelAdmin):
    list_display = (
        "recipient",
        "attempt_number",
        "status",
        "attempted_at",
    )

    list_filter = (
        "status",
        "attempted_at",
    )

    search_fields = (
        "recipient__email",
        "recipient__campaign__name",
        "error_message",
    )

    readonly_fields = (
        "id",
        "attempted_at",
    )

    raw_id_fields = (
        "recipient",
    )