"""Clear error types used by the service layer."""


class NotFoundError(Exception):
    """Raised when a record does not exist for this user."""


class ForbiddenError(Exception):
    """Raised when a user is not allowed to touch a record."""
