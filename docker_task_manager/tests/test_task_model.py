"""Unit tests for the Task model and its validators.

USE CASE 1: A task is created, and invalid data is rejected.
USE CASE 2: A task's record is written out and read back unchanged.

These tests exercise the model and the validators in isolation. Nothing
here reads a file, so the tests are fast and cannot fail because of a
missing directory or a stale tasks.txt.
"""

import unittest
from datetime import date

from exceptions import ValidationError
from models.enums import Priority, Status
from models.task import Task
from models.validators import (
    validate_due_date,
    validate_task_id,
    validate_title,
)


# ======================================================================
# USE CASE 1: Creating a task, and rejecting bad data
# ======================================================================

class TestCreatingATask(unittest.TestCase):
    """A user adds a task, and the system refuses invalid input."""

    def test_creates_task_with_valid_data(self):
        """A task built from valid values keeps every field."""
        task = Task(
            task_id=1,
            title="Write report",
            due_date="2026-09-01",
            description="Quarterly summary",
            priority=Priority.HIGH,
        )

        self.assertEqual(task.task_id, 1)
        self.assertEqual(task.title, "Write report")
        self.assertEqual(task.description, "Quarterly summary")
        self.assertEqual(task.due_date, date(2026, 9, 1))
        self.assertIs(task.priority, Priority.HIGH)
        self.assertIs(task.status, Status.PENDING)

    def test_new_task_defaults_to_pending_and_medium(self):
        """Status and priority fall back to sensible defaults."""
        task = Task(task_id=1, title="Tidy desk", due_date="2026-09-01")
        self.assertIs(task.status, Status.PENDING)
        self.assertIs(task.priority, Priority.MEDIUM)
        self.assertEqual(task.description, "")

    def test_strips_surrounding_whitespace_from_title(self):
        """A title typed with stray spaces is cleaned before storing."""
        task = Task(
            task_id=1, title="  Write report  ", due_date="2026-09-01"
        )
        self.assertEqual(task.title, "Write report")

    def test_rejects_empty_title(self):
        """A task must have a title."""
        for bad_title in ["", "   ", "\t"]:
            with self.subTest(title=repr(bad_title)):
                with self.assertRaises(ValidationError):
                    Task(task_id=1, title=bad_title,
                         due_date="2026-09-01")

    def test_rejects_title_containing_the_delimiter(self):
        """A title cannot hold the character that separates fields."""
        with self.assertRaises(ValidationError):
            Task(task_id=1, title="Write|report",
                 due_date="2026-09-01")

    def test_rejects_overlong_title(self):
        """A title longer than the maximum is refused."""
        with self.assertRaises(ValidationError):
            Task(task_id=1, title="x" * 61, due_date="2026-09-01")

    def test_rejects_invalid_due_dates(self):
        """Unparseable or impossible dates are refused."""
        for bad_date in ["not-a-date", "2026-13-01", "01-09-2026", ""]:
            with self.subTest(due_date=bad_date):
                with self.assertRaises(ValidationError):
                    Task(task_id=1, title="Task", due_date=bad_date)

    def test_rejects_invalid_task_ids(self):
        """Task IDs must be positive whole numbers."""
        for bad_id in [0, -1, "abc", "", 2.5, None]:
            with self.subTest(task_id=bad_id):
                with self.assertRaises(ValidationError):
                    Task(task_id=bad_id, title="Task",
                         due_date="2026-09-01")

    def test_rejects_unknown_priority(self):
        """A priority outside the defined set is refused."""
        with self.assertRaises(ValidationError):
            Task(task_id=1, title="Task", due_date="2026-09-01",
                 priority="Urgent")

    def test_validators_accept_equivalent_input_forms(self):
        """The validators normalise the different ways of typing a value."""
        self.assertEqual(validate_task_id("7"), 7)
        self.assertEqual(validate_task_id(7), 7)
        self.assertEqual(validate_title("  Hello  "), "Hello")
        self.assertEqual(
            validate_due_date("2026-09-01"), date(2026, 9, 1)
        )
        self.assertEqual(
            validate_due_date(date(2026, 9, 1)), date(2026, 9, 1)
        )

    def test_priority_is_case_insensitive(self):
        """Priority can be typed in any capitalisation."""
        for text in ["high", "HIGH", "High", " high "]:
            with self.subTest(text=text):
                self.assertIs(Priority.from_string(text), Priority.HIGH)


# ======================================================================
# USE CASE 2: Saving and reloading a task without losing data
# ======================================================================

class TestTaskSerialisation(unittest.TestCase):
    """A task converted to a record and back must be unchanged."""

    def setUp(self):
        """Build a task with every field populated."""
        self.task = Task(
            task_id=42,
            title="Write report",
            due_date="2026-09-01",
            description="Quarterly summary for the board",
            priority=Priority.HIGH,
            status=Status.IN_PROGRESS,
        )

    def test_record_round_trip_preserves_every_field(self):
        """to_record() followed by from_record() returns an equal task."""
        restored = Task.from_record(self.task.to_record())

        self.assertEqual(restored.task_id, self.task.task_id)
        self.assertEqual(restored.title, self.task.title)
        self.assertEqual(restored.description, self.task.description)
        self.assertEqual(restored.due_date, self.task.due_date)
        self.assertIs(restored.priority, self.task.priority)
        self.assertIs(restored.status, self.task.status)
        self.assertEqual(restored, self.task)

    def test_record_is_a_single_line(self):
        """A record must not contain a newline, or the file would break."""
        self.assertNotIn("\n", self.task.to_record())

    def test_round_trip_handles_empty_description(self):
        """A task with no description still survives the round trip."""
        task = Task(task_id=1, title="Tidy desk", due_date="2026-09-01")
        restored = Task.from_record(task.to_record())
        self.assertEqual(restored.description, "")
        self.assertEqual(restored, task)

    def test_rejects_record_with_too_few_fields(self):
        """A truncated line is reported rather than silently accepted."""
        with self.assertRaises(ValidationError):
            Task.from_record("1|Write report|2026-09-01")

    def test_rejects_record_with_invalid_field(self):
        """A line with a corrupt date is refused."""
        bad = "1|Write report||not-a-date|High|Pending"
        with self.assertRaises(ValidationError):
            Task.from_record(bad)

    def test_ignores_trailing_newline_on_a_record(self):
        """A line read straight from a file still parses."""
        restored = Task.from_record(self.task.to_record() + "\n")
        self.assertEqual(restored, self.task)


# ======================================================================
# USE CASE 3: Working through a task and tracking whether it is late
# ======================================================================

class TestTaskProgressAndDeadlines(unittest.TestCase):
    """A user completes tasks and checks which ones are overdue."""

    def setUp(self):
        """Create a task due on a fixed, known date."""
        self.task = Task(
            task_id=1, title="Write report", due_date="2026-09-01"
        )
        self.before_due = date(2026, 8, 15)
        self.after_due = date(2026, 9, 15)

    def test_marking_complete_changes_status(self):
        """Completing a pending task updates its status."""
        self.assertTrue(self.task.mark_complete())
        self.assertIs(self.task.status, Status.COMPLETE)
        self.assertTrue(self.task.is_complete)

    def test_marking_complete_twice_reports_no_change(self):
        """Completing an already-complete task is a no-op."""
        self.task.mark_complete()
        self.assertFalse(self.task.mark_complete())

    def test_reopening_a_completed_task(self):
        """A completed task can be moved back to pending."""
        self.task.mark_complete()
        self.assertTrue(self.task.reopen())
        self.assertIs(self.task.status, Status.PENDING)

    def test_reopening_a_pending_task_reports_no_change(self):
        """Reopening a task that was never complete changes nothing."""
        self.assertFalse(self.task.reopen())

    def test_task_is_overdue_after_its_due_date(self):
        """An unfinished task past its date is overdue."""
        self.assertTrue(self.task.is_overdue(self.after_due))

    def test_task_is_not_overdue_before_its_due_date(self):
        """A task with time left is not overdue."""
        self.assertFalse(self.task.is_overdue(self.before_due))

    def test_task_is_not_overdue_on_its_due_date(self):
        """A task is not late until the due date has actually passed."""
        self.assertFalse(self.task.is_overdue(date(2026, 9, 1)))

    def test_completed_task_is_never_overdue(self):
        """Finishing a task removes it from the overdue list."""
        self.task.mark_complete()
        self.assertFalse(self.task.is_overdue(self.after_due))

    def test_days_until_due_counts_forwards_and_backwards(self):
        """Days remaining is positive before, negative after."""
        self.assertEqual(
            self.task.days_until_due(date(2026, 8, 30)), 2
        )
        self.assertEqual(
            self.task.days_until_due(date(2026, 9, 3)), -2
        )

    def test_search_matching_ignores_case(self):
        """Keyword matching finds text regardless of capitalisation."""
        task = Task(
            task_id=1,
            title="Write Quarterly Report",
            due_date="2026-09-01",
            description="For the Board meeting",
        )
        self.assertTrue(task.matches("quarterly"))
        self.assertTrue(task.matches("BOARD"))
        self.assertFalse(task.matches("invoice"))

    def test_blank_keyword_matches_nothing(self):
        """An empty search term must not match every task."""
        self.assertFalse(self.task.matches(""))
        self.assertFalse(self.task.matches("   "))


if __name__ == "__main__":
    unittest.main(verbosity=2)
