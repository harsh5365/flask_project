"""Task use-case errors."""


class TaskNotFoundError(LookupError):
    """Raised when a requested task does not exist."""
