class DomainError(Exception):
    """Base exception for domain-level business errors."""

    code = "DOMAIN_ERROR"

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class InvalidCampaignTransition(DomainError):
    """Raised when an invalid campaign status transition is attempted."""

    code = "INVALID_CAMPAIGN_TRANSITION"

    def __init__(
        self,
        current_status: str,
        target_status: str,
    ):
        super().__init__(
            message=(
                "Campaign cannot transition from "
                f"'{current_status}' to '{target_status}'."
            )
        )

        self.current_status = current_status
        self.target_status = target_status