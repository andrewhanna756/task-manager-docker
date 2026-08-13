"""Custom exceptions used throughout the task manager application.

Defining a small exception hierarchy means the controller can raise a
meaningful error and the view can decide how to present it, without
either layer needing to inspect error message strings.
"""


class TaskManagerError(Exception):
    """Base class for every error raised by this application."""


class ValidationError(TaskManagerError):
    """Raised when user-supplied data fails a validation rule."""


class TaskNotFoundError(TaskManagerError):
    """Raised when an operation refers to a task ID that does not exist."""


class StorageError(TaskManagerError):
    """Raised when the data file cannot be read from or written to."""
