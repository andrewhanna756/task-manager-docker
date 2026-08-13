"""Enumerations describing the fixed sets of values a task may hold.

Using enums rather than bare strings means an invalid status cannot be
constructed by accident, and the set of legal values lives in exactly one
place.
"""

from enum import Enum

from exceptions import ValidationError


class Status(Enum):
    """The lifecycle states a task can be in."""

    PENDING = "Pending"
    IN_PROGRESS = "In Progress"
    COMPLETE = "Complete"

    @classmethod
    def from_string(cls, value):
        """Return the Status matching value, ignoring case and spacing.

        Raises ValidationError if the value does not match any status.
        """
        if isinstance(value, cls):
            return value
        if not isinstance(value, str):
            raise ValidationError("Status must be given as text.")

        cleaned = value.strip().lower()
        for member in cls:
            if member.value.lower() == cleaned:
                return member

        valid = ", ".join(member.value for member in cls)
        raise ValidationError(
            f"'{value}' is not a valid status. Valid options: {valid}."
        )


class Priority(Enum):
    """How urgent a task is, ordered from least to most urgent."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"

    @classmethod
    def from_string(cls, value):
        """Return the Priority matching value, ignoring case and spacing.

        Raises ValidationError if the value does not match any priority.
        """
        if isinstance(value, cls):
            return value
        if not isinstance(value, str):
            raise ValidationError("Priority must be given as text.")

        cleaned = value.strip().lower()
        for member in cls:
            if member.value.lower() == cleaned:
                return member

        valid = ", ".join(member.value for member in cls)
        raise ValidationError(
            f"'{value}' is not a valid priority. Valid options: {valid}."
        )

    @property
    def rank(self):
        """Return a sortable integer where a higher number is more urgent."""
        order = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
        return order[self.name]
