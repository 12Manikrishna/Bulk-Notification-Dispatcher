import csv
import io
from django.conf import settings
from django.core.mail import EmailMessage
from django.db import transaction
from django.template import Context, Engine
from django.utils import timezone

from apps.core.enums import (
 CampaignStatus,
 RecipientStatus,
)
from apps.core.models import (
 Campaign,
 Recipient,
)
from celery import shared_task
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from django.core.validators import validate_email
from django.db import transaction
from django.utils import timezone

from apps.core.enums import RecipientImportStatus
from apps.core.models import (
    Recipient,
    RecipientImport,
    RejectedRow,
)


@shared_task
def celery_health_check():
    return {
        "status": "healthy",
        "service": "celery-worker",
    }


def _flush_import_buffers(
    *,
    recipient_buffer,
    rejected_row_buffer,
):
    """Bulk-insert buffered recipient and rejection records."""

    batch_size = settings.CSV_IMPORT_BATCH_SIZE

    if recipient_buffer:
        Recipient.objects.bulk_create(
            recipient_buffer,
            batch_size=batch_size,
        )
        recipient_buffer.clear()

    if rejected_row_buffer:
        RejectedRow.objects.bulk_create(
            rejected_row_buffer,
            batch_size=batch_size,
        )
        rejected_row_buffer.clear()


def _update_import_progress(
    *,
    import_id,
    total_rows,
    accepted_rows,
    rejected_rows,
):
    """Persist import progress so the API can report it."""

    RecipientImport.objects.filter(
        id=import_id,
    ).update(
        total_rows=total_rows,
        accepted_rows=accepted_rows,
        rejected_rows=rejected_rows,
        updated_at=timezone.now(),
    )


@shared_task(
    name="core.ingest_recipient_csv",
)
def ingest_recipient_csv(import_id):
    """
    Stream a CSV file and create recipients and rejected-row records.

    The task is idempotent at the import-status level: an import that is
    no longer pending will not be processed again.
    """

    with transaction.atomic():
        recipient_import = (
            RecipientImport.objects
            .select_for_update()
            .select_related("campaign")
            .get(id=import_id)
        )

        if (
            recipient_import.status
            != RecipientImportStatus.PENDING
        ):
            return {
                "status": "skipped",
                "import_id": str(recipient_import.id),
                "reason": (
                    "Import is not in pending status."
                ),
            }

        recipient_import.status = (
            RecipientImportStatus.PROCESSING
        )
        recipient_import.started_at = timezone.now()
        recipient_import.processing_error = ""
        recipient_import.save(
            update_fields=[
                "status",
                "started_at",
                "processing_error",
                "updated_at",
            ],
        )

        campaign_id = recipient_import.campaign_id
        stored_file_name = (
            recipient_import.uploaded_file.name
        )

        total_rows = 0
        accepted_rows = 0
        rejected_rows = 0

        recipient_buffer = []
        rejected_row_buffer = []

        existing_emails = {
            email.strip().lower()
            for email in (
                Recipient.objects
                .filter(campaign_id=campaign_id)
                .values_list("email", flat=True)
                .iterator(chunk_size=2000)
            )
        }

        seen_emails = set(existing_emails)
        batch_size = settings.CSV_IMPORT_BATCH_SIZE

        try:
            with default_storage.open(
                stored_file_name,
                mode="rb",
            ) as binary_file:
                with io.TextIOWrapper(
                    binary_file,
                    encoding="utf-8-sig",
                    newline="",
                ) as text_file:
                    csv_reader = csv.reader(text_file)

                    raw_headers = next(csv_reader)
                    headers = [
                        header.strip()
                        for header in raw_headers
                    ]

                    for row_number, row_values in enumerate(
                        csv_reader,
                        start=2,
                    ):
                        total_rows += 1

                        row_data = {
                            header: (
                                row_values[index]
                                if index < len(row_values)
                                else ""
                            )
                            for index, header in enumerate(headers)
                        }

                        if len(row_values) > len(headers):
                            row_data["_extra_columns"] = (
                                row_values[len(headers):]
                            )

                            rejected_rows += 1
                            rejected_row_buffer.append(
                                RejectedRow(
                                    campaign_id=campaign_id,
                                    recipient_import_id=import_id,
                                    row_number=row_number,
                                    original_data=row_data,
                                    rejection_reason=(
                                        "Row contains more values "
                                        "than the CSV header."
                                    ),
                                )
                            )

                        else:
                            raw_email = row_data.get(
                                "email",
                                "",
                            )
                            normalized_email = (
                                raw_email.strip().lower()
                            )

                            rejection_reason = None

                            if not normalized_email:
                                rejection_reason = (
                                    "Email address is required."
                                )
                            else:
                                try:
                                    validate_email(
                                        normalized_email
                                    )
                                except ValidationError:
                                    rejection_reason = (
                                        "Invalid email address."
                                    )

                            if (
                                rejection_reason is None
                                and normalized_email in seen_emails
                            ):
                                rejection_reason = (
                                    "Duplicate email address "
                                    "within this campaign."
                                )

                            if rejection_reason is not None:
                                rejected_rows += 1
                                rejected_row_buffer.append(
                                    RejectedRow(
                                        campaign_id=campaign_id,
                                        recipient_import_id=import_id,
                                        row_number=row_number,
                                        original_data=row_data,
                                        rejection_reason=(
                                            rejection_reason
                                        ),
                                    )
                                )

                            else:
                                variables = {
                                    key: value.strip()
                                    for key, value in row_data.items()
                                    if key != "email"
                                }

                                recipient_buffer.append(
                                    Recipient(
                                        campaign_id=campaign_id,
                                        recipient_import_id=import_id,
                                        email=normalized_email,
                                        variables=variables,
                                    )
                                )

                                accepted_rows += 1
                                seen_emails.add(
                                    normalized_email
                                )

                        if total_rows % batch_size == 0:
                            _flush_import_buffers(
                                recipient_buffer=(
                                    recipient_buffer
                                ),
                                rejected_row_buffer=(
                                    rejected_row_buffer
                                ),
                            )

                            _update_import_progress(
                                import_id=import_id,
                                total_rows=total_rows,
                                accepted_rows=accepted_rows,
                                rejected_rows=rejected_rows,
                            )

            _flush_import_buffers(
                recipient_buffer=recipient_buffer,
                rejected_row_buffer=rejected_row_buffer,
            )

            RecipientImport.objects.filter(
                id=import_id,
            ).update(
                status=RecipientImportStatus.COMPLETED,
                total_rows=total_rows,
                accepted_rows=accepted_rows,
                rejected_rows=rejected_rows,
                processing_error="",
                completed_at=timezone.now(),
                updated_at=timezone.now(),
            )

            return {
                "status": "completed",
                "import_id": str(import_id),
                "total_rows": total_rows,
                "accepted_rows": accepted_rows,
                "rejected_rows": rejected_rows,
            }

        except Exception as exc:
            RecipientImport.objects.filter(
                id=import_id,
            ).update(
                status=RecipientImportStatus.FAILED,
                processing_error=str(exc),
                completed_at=timezone.now(),
                updated_at=timezone.now(),
            )

            raise

def _render_campaign_message(
    *,
    campaign,
    recipient,
):
    """Render personalized subject and body content."""

    context_data = {
        "email": recipient.email,
        **(recipient.variables or {}),
    }

    template_engine = Engine.get_default()

    subject_template = template_engine.from_string(
        campaign.subject
    )

    body_template = template_engine.from_string(
        campaign.body_template
    )

    context = Context(
        context_data,
        autoescape=False,
    )

    subject = subject_template.render(context)
    body = body_template.render(context)

    # Email subjects must not contain line breaks.
    subject = (
        subject
        .replace("\r", " ")
        .replace("\n", " ")
        .strip()
    )

    return subject, body


def _send_to_recipient(
    *,
    campaign,
    recipient,
):
    """Send one recipient email and update its status."""

    attempted_at = timezone.now()
    attempt_number = recipient.attempt_count + 1

    try:
        subject, body = _render_campaign_message(
            campaign=campaign,
            recipient=recipient,
        )

        message = EmailMessage(
            subject=subject,
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient.email],
        )

        sent_count = message.send(
            fail_silently=False,
        )

        if sent_count != 1:
            raise RuntimeError(
                "The email backend did not confirm delivery."
            )

    except Exception as exc:
        Recipient.objects.filter(
            id=recipient.id,
            status=RecipientStatus.PENDING,
        ).update(
            status=RecipientStatus.FAILED,
            attempt_count=attempt_number,
            last_attempt_at=attempted_at,
            error_message=str(exc)[:2000],
            updated_at=timezone.now(),
        )

        return {
            "status": "failed",
            "recipient_id": str(recipient.id),
            "email": recipient.email,
            "error": str(exc),
        }

    Recipient.objects.filter(
        id=recipient.id,
        status=RecipientStatus.PENDING,
    ).update(
        status=RecipientStatus.SENT,
        attempt_count=attempt_number,
        last_attempt_at=attempted_at,
        error_message="",
        sent_at=timezone.now(),
        updated_at=timezone.now(),
    )

    return {
        "status": "sent",
        "recipient_id": str(recipient.id),
        "email": recipient.email,
    }


@shared_task(
    name="core.dispatch_campaign",
)
def dispatch_campaign(campaign_id):
    """
    Send a campaign to all currently pending recipients.

    The campaign status is checked before every recipient so a
    cancellation request can stop additional messages.
    """

    sent_count = 0
    failed_count = 0

    try:
        campaign = Campaign.objects.get(
            id=campaign_id,
        )

        if campaign.status != CampaignStatus.SENDING:
            return {
                "status": "skipped",
                "campaign_id": str(campaign_id),
                "reason": (
                    "Campaign is not in sending status."
                ),
            }

        recipient_ids = list(
            Recipient.objects
            .filter(
                campaign_id=campaign_id,
                status=RecipientStatus.PENDING,
            )
            .order_by("created_at")
            .values_list("id", flat=True)
        )

        for recipient_id in recipient_ids:
            current_campaign_status = (
                Campaign.objects
                .filter(id=campaign_id)
                .values_list("status", flat=True)
                .first()
            )

            if (
                current_campaign_status
                != CampaignStatus.SENDING
            ):
                return {
                    "status": "cancelled",
                    "campaign_id": str(campaign_id),
                    "sent_count": sent_count,
                    "failed_count": failed_count,
                }

            recipient = (
                Recipient.objects
                .filter(
                    id=recipient_id,
                    status=RecipientStatus.PENDING,
                )
                .first()
            )

            if recipient is None:
                continue

            result = _send_to_recipient(
                campaign=campaign,
                recipient=recipient,
            )

            if result["status"] == "sent":
                sent_count += 1
            else:
                failed_count += 1

        campaign.refresh_from_db()

        if campaign.status == CampaignStatus.CANCELLED:
            return {
                "status": "cancelled",
                "campaign_id": str(campaign_id),
                "sent_count": sent_count,
                "failed_count": failed_count,
            }

        if campaign.status != CampaignStatus.SENDING:
            return {
                "status": "stopped",
                "campaign_id": str(campaign_id),
                "sent_count": sent_count,
                "failed_count": failed_count,
            }

        remaining_pending = (
            Recipient.objects
            .filter(
                campaign_id=campaign_id,
                status=RecipientStatus.PENDING,
            )
            .exists()
        )

        if not remaining_pending:
            Campaign.objects.filter(
                id=campaign_id,
                status=CampaignStatus.SENDING,
            ).update(
                status=CampaignStatus.COMPLETED,
                completed_at=timezone.now(),
                failure_reason="",
                updated_at=timezone.now(),
            )

        return {
            "status": "completed",
            "campaign_id": str(campaign_id),
            "sent_count": sent_count,
            "failed_count": failed_count,
        }

    except Exception as exc:
        Campaign.objects.filter(
            id=campaign_id,
            status=CampaignStatus.SENDING,
        ).update(
            status=CampaignStatus.FAILED,
            failed_at=timezone.now(),
            failure_reason=str(exc)[:2000],
            updated_at=timezone.now(),
        )

        raise