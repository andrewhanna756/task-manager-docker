"""Pure validation functions for task and user data.

Every function here either returns a cleaned value or raises a
ValidationError. None of them read input, print output, or touch the
file system, which makes them straightforward to unit test on their own.

The field delimiter used by the file-based data access layer is defined
here as well, because the text validators must reject any value that
would corrupt a stored record.
"""

from datetime import date, datetime

from exceptions import ValidationError

# The character used to separate fields in the stored data file.
FIELD_DELIMITER = "|"

MAX_TITLE_LENGTH = 60
MAX_DESCRIPTION_LENGTH = 200
MAX_USERNAME_LENGTH = 30


def validate_task_id(value):
    """Return value as a positive integer task ID.

    Accepts an int or a string of digits. Raises ValidationError for
    anything else, including zero and negative numbers.
    """
    if isinstance(value, bool):
        raise ValidationError("Task ID must be a whole number.")

    if isinstance(value, int):
        task_id = value
    elif isinstance(value, str) and value.strip().isdigit():
        task_id = int(value.strip())
    else:
        raise ValidationError("Task ID must be a whole number.")

    if task_id < 1:
        raise ValidationError("Task ID must be 1 or greater.")
    return task_id


def validate_text(value, field_name, max_length, allow_empty=False):
    """Return value stripped of surrounding whitespace.

    Raises ValidationError if the value is not text, is empty when it may
    not be, exceeds max_length, or contains the field delimiter.
    """
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be text.")

    cleaned = value.strip()

    if not cleaned and not allow_empty:
        raise ValidationError(f"{field_name} cannot be empty.")

    if len(cleaned) > max_length:
        raise ValidationError(
            f"{field_name} cannot be longer than {max_length} characters."
        )

    if FIELD_DELIMITER in cleaned:
        raise ValidationError(
            f"{field_name} cannot contain the "
            f"'{FIELD_DELIMITER}' character."
        )

    return cleaned


def validate_title(value):
    """Return a cleaned, non-empty task title."""
    return validate_text(value, "Title", MAX_TITLE_LENGTH)


def validate_description(value):
    """Return a cleaned task description, which may be empty."""
    return validate_text(
        value, "Description", MAX_DESCRIPTION_LENGTH, allow_empty=True
    )


def validate_username(value):
    """Return a cleaned, non-empty username."""
    return validate_text(value, "Username", MAX_USERNAME_LENGTH)


def validate_due_date(value):
    """Return value as a datetime.date.

    Accepts a date object or a string in ISO format (YYYY-MM-DD).
    Raises ValidationError for any other type or an unparseable string.
    """
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value

    if not isinstance(value, str):
        raise ValidationError(
            "Due date must be a date or a string in YYYY-MM-DD format."
        )

    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError(
            f"'{value}' is not a valid date. Use the format YYYY-MM-DD."
        ) from None
