"""The Task model: a single unit of work tracked by the application.

A Task validates its own data on construction and whenever a field is
changed, so an invalid Task cannot exist. Serialisation to and from the
stored record format also lives here, because the model owns the shape of
its own data. Note that these methods only convert to and from a string;
actually reading or writing a file is the data access layer's job.
"""

from datetime import date

from models.enums import Priority, Status
from models.validators import (
    FIELD_DELIMITER,
    validate_description,
    validate_due_date,
    validate_task_id,
    validate_title,
)
from exceptions import ValidationError

# The number of fields written per record in the data file.
RECORD_FIELD_COUNT = 6


class Task:
    """A single task, with a title, due date, priority and status."""

    def __init__(self, task_id, title, due_date, description="",
                 priority=Priority.MEDIUM, status=Status.PENDING):
        """Create a task, validating every field before storing it."""
        self._task_id = validate_task_id(task_id)
        self._title = validate_title(title)
        self._due_date = validate_due_date(due_date)
        self._description = validate_description(description)
        self._priority = Priority.from_string(priority)
        self._status = Status.from_string(status)

    # ------------------------------------------------------------------
    # Read-only properties
    # ------------------------------------------------------------------

    @property
    def task_id(self):
        """Return the task's unique identifier."""
        return self._task_id

    @property
    def title(self):
        """Return the task's title."""
        return self._title

    @property
    def description(self):
        """Return the task's description."""
        return self._description

    @property
    def due_date(self):
        """Return the task's due date as a datetime.date."""
        return self._due_date

    @property
    def priority(self):
        """Return the task's Priority."""
        return self._priority

    @property
    def status(self):
        """Return the task's Status."""
        return self._status

    @property
    def is_complete(self):
        """Return True if the task has been completed."""
        return self._status is Status.COMPLETE

    # ------------------------------------------------------------------
    # Field updates (each validates before assigning)
    # ------------------------------------------------------------------

    def set_title(self, value):
        """Replace the task's title with a validated new value."""
        self._title = validate_title(value)

    def set_description(self, value):
        """Replace the task's description with a validated new value."""
        self._description = validate_description(value)

    def set_due_date(self, value):
        """Replace the task's due date with a validated new value."""
        self._due_date = validate_due_date(value)

    def set_priority(self, value):
        """Replace the task's priority with a validated new value."""
        self._priority = Priority.from_string(value)

    def set_status(self, value):
        """Replace the task's status with a validated new value."""
        self._status = Status.from_string(value)

    # ------------------------------------------------------------------
    # Behaviour
    # ------------------------------------------------------------------

    def mark_complete(self):
        """Mark the task as complete.

        Returns True if this changed the task, and False if the task was
        already complete, so the caller can tell the difference between a
        real change and a no-op.
        """
        if self.is_complete:
            return False
        self._status = Status.COMPLETE
        return True

    def reopen(self):
        """Move a completed task back to pending.

        Returns True if this changed the task, False if it was not
        complete to begin with.
        """
        if not self.is_complete:
            return False
        self._status = Status.PENDING
        return True

    def is_overdue(self, today=None):
        """Return True if the task is unfinished and past its due date.

        A completed task is never overdue, however old it is. The today
        argument exists so tests can check this without depending on the
        real system clock.
        """
        if self.is_complete:
            return False
        reference = today if today is not None else date.today()
        return self._due_date < reference

    def days_until_due(self, today=None):
        """Return days until the due date; negative if it has passed."""
        reference = today if today is not None else date.today()
        return (self._due_date - reference).days

    def matches(self, keyword):
        """Return True if keyword appears in the title or description.

        The comparison ignores case, so a clerk searching for "report"
        finds a task titled "Quarterly Report".
        """
        if not isinstance(keyword, str) or not keyword.strip():
            return False
        needle = keyword.strip().lower()
        return (needle in self._title.lower()
                or needle in self._description.lower())

    # ------------------------------------------------------------------
    # Serialisation (string conversion only; no file access)
    # ------------------------------------------------------------------

    def to_record(self):
        """Return the task as a single delimited line of text."""
        fields = [
            str(self._task_id),
            self._title,
            self._description,
            self._due_date.isoformat(),
            self._priority.value,
            self._status.value,
        ]
        return FIELD_DELIMITER.join(fields)

    @classmethod
    def from_record(cls, line):
        """Build a Task from a delimited line of text.

        Raises ValidationError if the line has the wrong number of fields
        or if any individual field is invalid.
        """
        if not isinstance(line, str):
            raise ValidationError("A record must be a line of text.")

        fields = line.rstrip("\n").split(FIELD_DELIMITER)
        if len(fields) != RECORD_FIELD_COUNT:
            raise ValidationError(
                f"Expected {RECORD_FIELD_COUNT} fields in the record but "
                f"found {len(fields)}."
            )

        task_id, title, description, due_date, priority, status = fields
        return cls(
            task_id=task_id,
            title=title,
            due_date=due_date,
            description=description,
            priority=priority,
            status=status,
        )

    # ------------------------------------------------------------------
    # Dunder methods
    # ------------------------------------------------------------------

    def __eq__(self, other):
        """Two tasks are equal when every stored field matches."""
        if not isinstance(other, Task):
            return NotImplemented
        return self.to_record() == other.to_record()

    def __hash__(self):
        """Hash on the record form so tasks can live in sets and dicts."""
        return hash(self.to_record())

    def __repr__(self):
        """Return an unambiguous representation, useful in test output."""
        return (
            f"Task(task_id={self._task_id}, title={self._title!r}, "
            f"due_date={self._due_date.isoformat()!r}, "
            f"priority={self._priority.value!r}, "
            f"status={self._status.value!r})"
        )
