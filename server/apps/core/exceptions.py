import logging
from typing import Any

from rest_framework import status
from rest_framework.exceptions import (
    AuthenticationFailed,
    MethodNotAllowed,
    NotAuthenticated,
    NotFound,
    ParseError,
    PermissionDenied,
    Throttled,
    UnsupportedMediaType,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler

from apps.core.responses import error_response


logger = logging.getLogger(__name__)


class DomainError(Exception):
    """Base exception for application business-rule errors."""

    code = "DOMAIN_ERROR"
    status_code = status.HTTP_400_BAD_REQUEST

    def __init__(
        self,
        message: str,
        *,
        details: Any = None,
    ):
        self.message = message
        self.details = details
        super().__init__(message)


class InvalidCampaignTransition(DomainError):
    """Raised when a campaign lifecycle transition is invalid."""

    code = "INVALID_CAMPAIGN_TRANSITION"
    status_code = status.HTTP_409_CONFLICT

    def __init__(
        self,
        current_status: str,
        target_status: str,
    ):
        self.current_status = current_status
        self.target_status = target_status

        super().__init__(
            message=(
                "Campaign cannot transition from "
                f"'{current_status}' to '{target_status}'."
            ),
            details={
                "current_status": current_status,
                "target_status": target_status,
            },
        )


class CampaignNotFound(DomainError):
    """Raised when the requested campaign does not exist."""

    code = "CAMPAIGN_NOT_FOUND"
    status_code = status.HTTP_404_NOT_FOUND

    def __init__(self, campaign_id):
        super().__init__(
            message="Campaign was not found.",
            details={
                "campaign_id": str(campaign_id),
            },
        )


class CampaignNotEditable(DomainError):
    """Raised when an attempt is made to edit a non-draft campaign."""

    code = "CAMPAIGN_NOT_EDITABLE"
    status_code = status.HTTP_409_CONFLICT

    def __init__(self, current_status: str):
        super().__init__(
            message="Only draft campaigns can be edited.",
            details={
                "current_status": current_status,
                "required_status": "draft",
            },
        )


class CampaignNotDeletable(DomainError):
    """Raised when an attempt is made to delete a non-draft campaign."""

    code = "CAMPAIGN_NOT_DELETABLE"
    status_code = status.HTTP_409_CONFLICT

    def __init__(self, current_status: str):
        super().__init__(
            message="Only draft campaigns can be deleted.",
            details={
                "current_status": current_status,
                "required_status": "draft",
            },
        )

class CampaignNotImportable(DomainError):
    """Raised when recipients are uploaded to a non-draft campaign."""

    code = "CAMPAIGN_NOT_IMPORTABLE"
    status_code = status.HTTP_409_CONFLICT

    def __init__(self, current_status: str):
        super().__init__(
        message=(
        "Recipients can be imported only while "
        "the campaign is in draft."
        ),
        details={
        "current_status": current_status,
        "required_status": "draft",
        },
        )


class ActiveRecipientImportExists(DomainError):
    """Raised when a campaign already has an active import."""

    code = "ACTIVE_RECIPIENT_IMPORT_EXISTS"
    status_code = status.HTTP_409_CONFLICT

    def __init__(self, import_id):
        super().__init__(
        message=(
        "This campaign already has a recipient "
        "import being processed."
        ),
        details={
        "import_id": str(import_id),
        },
        )


class RecipientImportNotFound(DomainError):
    """Raised when a recipient import does not exist."""

    code = "RECIPIENT_IMPORT_NOT_FOUND"
    status_code = status.HTTP_404_NOT_FOUND

    def __init__(self, import_id):
        super().__init__(
        message="Recipient import was not found.",
        details={
        "import_id": str(import_id),
        },
        )


class InvalidCSVUpload(DomainError):
    """Raised when an uploaded CSV cannot be accepted."""

    code = "INVALID_CSV_UPLOAD"
    status_code = status.HTTP_400_BAD_REQUEST

    def __init__(
    self,
    message: str,
    *,
    details=None,
    ):
        super().__init__(
        message=message,
        details=details,
        )
def _get_api_error_code(exc, response) -> str:
    """Return a stable application error code for a DRF exception."""

    if isinstance(exc, ValidationError):
        return "VALIDATION_ERROR"

    if isinstance(exc, ParseError):
        return "INVALID_JSON"

    if isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
        return "AUTHENTICATION_ERROR"

    if isinstance(exc, PermissionDenied):
        return "PERMISSION_DENIED"

    if isinstance(exc, NotFound):
        return "NOT_FOUND"

    if isinstance(exc, MethodNotAllowed):
        return "METHOD_NOT_ALLOWED"

    if isinstance(exc, UnsupportedMediaType):
        return "UNSUPPORTED_MEDIA_TYPE"

    if isinstance(exc, Throttled):
        return "REQUEST_THROTTLED"

    return f"HTTP_{response.status_code}_ERROR"


def _get_api_error_message(exc, response) -> str:
    """Return a readable message for a DRF exception."""

    if isinstance(exc, ValidationError):
        return "Request validation failed."

    if isinstance(response.data, dict):
        detail = response.data.get("detail")

        if detail:
            return str(detail)

    return "The request could not be completed."


def api_exception_handler(exc, context):
    """
    Convert domain and Django REST Framework exceptions into the
    application's common JSON response envelope.
    """

    if isinstance(exc, DomainError):
        return Response(
            error_response(
                code=exc.code,
                message=exc.message,
                details=exc.details,
            ),
            status=exc.status_code,
        )

    response = exception_handler(exc, context)

    if response is not None:
        response.data = error_response(
            code=_get_api_error_code(exc, response),
            message=_get_api_error_message(exc, response),
            details=response.data,
        )

        return response

    logger.error(
        "Unhandled API exception",
        exc_info=(
            type(exc),
            exc,
            exc.__traceback__,
        ),
    )

    return Response(
        error_response(
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected server error occurred.",
            details=None,
        ),
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )

class CampaignNotSendable(DomainError):
    """Raised when a campaign cannot start delivery."""

    code = "CAMPAIGN_NOT_SENDABLE"
    status_code = status.HTTP_409_CONFLICT

    def __init__(self, current_status: str):
        super().__init__(
            message=(
                "Only a draft campaign can start delivery."
            ),
            details={
                "current_status": current_status,
                "required_status": "draft",
            },
        )


class CampaignHasNoPendingRecipients(DomainError):
    """Raised when a campaign has no recipients to send."""

    code = "CAMPAIGN_HAS_NO_PENDING_RECIPIENTS"
    status_code = status.HTTP_409_CONFLICT

    def __init__(self):
        super().__init__(
            message=(
                "The campaign has no pending recipients."
            ),
            details=None,
        )


class CampaignImportStillActive(DomainError):
    """Raised when sending is attempted during an import."""

    code = "CAMPAIGN_IMPORT_STILL_ACTIVE"
    status_code = status.HTTP_409_CONFLICT

    def __init__(self, import_id):
        super().__init__(
            message=(
                "Campaign delivery cannot start while a "
                "recipient import is still active."
            ),
            details={
                "import_id": str(import_id),
            },
        )


class CampaignNotCancellable(DomainError):
    """Raised when a campaign cannot be cancelled."""

    code = "CAMPAIGN_NOT_CANCELLABLE"
    status_code = status.HTTP_409_CONFLICT

    def __init__(self, current_status: str):
        super().__init__(
            message=(
                "Only a sending campaign can be cancelled."
            ),
            details={
                "current_status": current_status,
                "required_status": "sending",
            },
        )