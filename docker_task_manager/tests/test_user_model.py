"""Unit tests for the User model.

USE CASE 7: A user account is created and their password is checked at
login, without the password ever being stored in readable form.
"""

import unittest

from exceptions import ValidationError
from models.user import Role, User, hash_password


class TestUserAccounts(unittest.TestCase):
    """Accounts are created with a role and a hashed password."""

    def setUp(self):
        """Create a standard user account."""
        self.user = User(
            user_id=1, username="jsmith", password="correct-horse"
        )

    def test_creates_user_with_expected_fields(self):
        """A new account keeps its ID, username and role."""
        self.assertEqual(self.user.user_id, 1)
        self.assertEqual(self.user.username, "jsmith")
        self.assertIs(self.user.role, Role.USER)

    def test_defaults_to_the_standard_role(self):
        """A user is not an administrator unless told otherwise."""
        self.assertFalse(self.user.is_admin)

    def test_creates_an_admin_account(self):
        """An account can be created with the admin role."""
        admin = User(
            user_id=2, username="root", password="admin-password",
            role=Role.ADMIN,
        )
        self.assertTrue(admin.is_admin)

    def test_role_can_be_given_as_text(self):
        """The role accepts a string as well as an enum member."""
        admin = User(
            user_id=2, username="root", password="admin-password",
            role="admin",
        )
        self.assertIs(admin.role, Role.ADMIN)

    def test_rejects_an_unknown_role(self):
        """A role outside the defined set is refused."""
        with self.assertRaises(ValidationError):
            User(user_id=2, username="root", password="a-password",
                 role="superuser")

    def test_rejects_an_empty_username(self):
        """An account must have a username."""
        with self.assertRaises(ValidationError):
            User(user_id=1, username="   ", password="a-password")

    def test_rejects_a_short_password(self):
        """A password below the minimum length is refused."""
        with self.assertRaises(ValidationError):
            User(user_id=1, username="jsmith", password="short")

    def test_requires_a_password_or_a_stored_hash(self):
        """A user cannot be built with no credentials at all."""
        with self.assertRaises(ValidationError):
            User(user_id=1, username="jsmith")


class TestPasswordHandling(unittest.TestCase):
    """Passwords are hashed, salted, and never compared directly."""

    def setUp(self):
        """Create a user with a known password."""
        self.password = "correct-horse"
        self.user = User(
            user_id=1, username="jsmith", password=self.password
        )

    def test_accepts_the_correct_password(self):
        """The right password is recognised at login."""
        self.assertTrue(self.user.check_password(self.password))

    def test_rejects_the_wrong_password(self):
        """A wrong password is refused."""
        self.assertFalse(self.user.check_password("wrong-password"))

    def test_rejects_a_non_string_password(self):
        """A non-text candidate is refused rather than raising."""
        self.assertFalse(self.user.check_password(None))
        self.assertFalse(self.user.check_password(12345))

    def test_password_is_case_sensitive(self):
        """Capitalisation matters when checking a password."""
        self.assertFalse(self.user.check_password("CORRECT-HORSE"))

    def test_same_password_produces_different_hashes(self):
        """Random salting means two identical passwords differ on disk."""
        first_salt, first_hash = hash_password("correct-horse")
        second_salt, second_hash = hash_password("correct-horse")

        self.assertNotEqual(first_salt, second_salt)
        self.assertNotEqual(first_hash, second_hash)

    def test_same_salt_reproduces_the_same_hash(self):
        """Hashing is deterministic once the salt is fixed."""
        salt, digest = hash_password("correct-horse")
        _, repeated = hash_password("correct-horse", salt=salt)
        self.assertEqual(digest, repeated)

    def test_repr_does_not_leak_the_password_hash(self):
        """Printing a user must not expose their credentials."""
        text = repr(self.user)

        self.assertIn("jsmith", text)
        self.assertNotIn(self.password, text)
        self.assertNotIn("password_hash", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
