"""The User model: someone who logs in and owns tasks.

Passwords are stored as a salted SHA-256 hash rather than as plain text.
A production system would use a purpose-built password hash such as
bcrypt or Argon2, which are deliberately slow; SHA-256 is used here
because it is available in the standard library and keeps the example
self-contained.
"""

import hashlib
import secrets
from enum import Enum

from models.validators import validate_task_id, validate_username
from exceptions import ValidationError

SALT_BYTES = 16
MIN_PASSWORD_LENGTH = 8


class Role(Enum):
    """The permission levels a user may hold."""

    USER = "User"
    ADMIN = "Admin"

    @classmethod
    def from_string(cls, value):
        """Return the Role matching value, ignoring case and spacing."""
        if isinstance(value, cls):
            return value
        if not isinstance(value, str):
            raise ValidationError("Role must be given as text.")

        cleaned = value.strip().lower()
        for member in cls:
            if member.value.lower() == cleaned:
                return member

        valid = ", ".join(member.value for member in cls)
        raise ValidationError(
            f"'{value}' is not a valid role. Valid options: {valid}."
        )


def hash_password(password, salt=None):
    """Return (salt, hash) for the given password.

    A random salt is generated unless one is supplied, which lets the
    verification path re-hash a candidate password with the stored salt.
    """
    if not isinstance(password, str):
        raise ValidationError("Password must be text.")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
        )

    if salt is None:
        salt = secrets.token_hex(SALT_BYTES)

    digest = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return salt, digest


class User:
    """A person who uses the application."""

    def __init__(self, user_id, username, password=None, role=Role.USER,
                 salt=None, password_hash=None):
        """Create a user.

        Either supply a plain password (which is hashed immediately) or
        supply an existing salt and password_hash when rebuilding a user
        that was loaded from storage.
        """
        self._user_id = validate_task_id(user_id)
        self._username = validate_username(username)
        self._role = Role.from_string(role)

        if password is not None:
            self._salt, self._password_hash = hash_password(password)
        elif salt is not None and password_hash is not None:
            self._salt = salt
            self._password_hash = password_hash
        else:
            raise ValidationError(
                "A user needs either a password or a stored salt and hash."
            )

    @property
    def user_id(self):
        """Return the user's unique identifier."""
        return self._user_id

    @property
    def username(self):
        """Return the user's username."""
        return self._username

    @property
    def role(self):
        """Return the user's Role."""
        return self._role

    @property
    def is_admin(self):
        """Return True if the user holds the admin role."""
        return self._role is Role.ADMIN

    def check_password(self, candidate):
        """Return True if candidate matches the stored password.

        The comparison uses a constant-time function so that timing
        differences do not leak information about the stored hash.
        """
        if not isinstance(candidate, str):
            return False
        digest = hashlib.sha256(
            (self._salt + candidate).encode("utf-8")
        ).hexdigest()
        return secrets.compare_digest(digest, self._password_hash)

    def set_role(self, value):
        """Replace the user's role with a validated new value."""
        self._role = Role.from_string(value)

    def __repr__(self):
        """Return a representation that never exposes the password hash."""
        return (
            f"User(user_id={self._user_id}, "
            f"username={self._username!r}, role={self._role.value!r})"
        )
