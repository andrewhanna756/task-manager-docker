"""Unit tests for the TaskController.

USE CASE 4: A user adds tasks to their list.
USE CASE 5: A user finds the tasks they care about right now.
USE CASE 6: A user edits and removes tasks.

Every test here injects an InMemoryTaskRepository into the controller, so
the whole controller layer is exercised without a single file being
opened. That is what keeps these tests fast and free of any dependency on
the state of the disk.
"""

import unittest
from datetime import date

from controllers.task_controller import TaskController
from data_access.memory_repository import InMemoryTaskRepository
from exceptions import TaskNotFoundError, ValidationError
from models.enums import Priority, Status
from models.task import Task


class BaseControllerTest(unittest.TestCase):
    """Shared setup: a controller backed by in-memory storage."""

    def setUp(self):
        """Create an empty controller and a fixed reference date."""
        self.repository = InMemoryTaskRepository()
        self.controller = TaskController(self.repository)
        self.today = date(2026, 8, 15)

    def seed_tasks(self):
        """Add a small, known set of tasks for querying tests."""
        self.controller.create_task(
            title="Write quarterly report",
            due_date="2026-08-01",
            description="Summary for the board",
            priority=Priority.HIGH,
        )
        self.controller.create_task(
            title="Book flights",
            due_date="2026-09-20",
            description="Conference travel",
            priority=Priority.MEDIUM,
        )
        self.controller.create_task(
            title="Water the plants",
            due_date="2026-08-20",
            priority=Priority.LOW,
        )


# ======================================================================
# USE CASE 4: Adding tasks to the list
# ======================================================================

class TestAddingTasks(BaseControllerTest):
    """A user creates tasks and the system stores them correctly."""

    def test_creates_and_stores_a_task(self):
        """A created task is returned and can be retrieved again."""
        task = self.controller.create_task(
            title="Write report", due_date="2026-09-01"
        )

        self.assertEqual(task.title, "Write report")
        self.assertEqual(self.repository.count(), 1)
        self.assertEqual(self.controller.get_task(task.task_id), task)

    def test_assigns_sequential_ids_automatically(self):
        """The caller never picks an ID; the repository allocates them."""
        first = self.controller.create_task("First", "2026-09-01")
        second = self.controller.create_task("Second", "2026-09-02")
        third = self.controller.create_task("Third", "2026-09-03")

        self.assertEqual(
            [first.task_id, second.task_id, third.task_id], [1, 2, 3]
        )

    def test_reuses_the_next_free_id_after_a_deletion(self):
        """IDs continue upward from the highest in use."""
        self.controller.create_task("First", "2026-09-01")
        second = self.controller.create_task("Second", "2026-09-02")
        self.controller.delete_task(second.task_id)

        third = self.controller.create_task("Third", "2026-09-03")
        self.assertEqual(third.task_id, 2)

    def test_rejects_a_task_with_invalid_data(self):
        """An invalid task is refused and nothing is stored."""
        with self.assertRaises(ValidationError):
            self.controller.create_task(title="", due_date="2026-09-01")

        self.assertEqual(self.repository.count(), 0)

    def test_rejects_a_task_with_an_invalid_date(self):
        """A bad due date is refused and nothing is stored."""
        with self.assertRaises(ValidationError):
            self.controller.create_task("Task", "31st of never")

        self.assertEqual(self.repository.count(), 0)

    def test_new_tasks_start_pending(self):
        """A newly created task is not complete."""
        task = self.controller.create_task("Task", "2026-09-01")
        self.assertIs(task.status, Status.PENDING)
        self.assertFalse(task.is_complete)


# ======================================================================
# USE CASE 5: Finding the tasks that matter right now
# ======================================================================

class TestFindingTasks(BaseControllerTest):
    """A user searches, filters and sorts their task list."""

    def setUp(self):
        """Start each test with the same three known tasks."""
        super().setUp()
        self.seed_tasks()

    def test_lists_every_task_in_id_order(self):
        """Listing returns all tasks, lowest ID first."""
        tasks = self.controller.list_tasks()
        self.assertEqual(len(tasks), 3)
        self.assertEqual([task.task_id for task in tasks], [1, 2, 3])

    def test_finds_tasks_by_keyword_in_the_title(self):
        """Searching matches text in the title."""
        results = self.controller.search_tasks("report")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].title, "Write quarterly report")

    def test_finds_tasks_by_keyword_in_the_description(self):
        """Searching also matches text in the description."""
        results = self.controller.search_tasks("conference")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].title, "Book flights")

    def test_search_returns_empty_list_when_nothing_matches(self):
        """An unmatched search returns nothing rather than raising."""
        self.assertEqual(self.controller.search_tasks("penguin"), [])

    def test_filters_by_status(self):
        """Filtering by status returns only tasks in that state."""
        self.controller.mark_complete(1)

        pending = self.controller.filter_by_status(Status.PENDING)
        complete = self.controller.filter_by_status("Complete")

        self.assertEqual(len(pending), 2)
        self.assertEqual(len(complete), 1)
        self.assertEqual(complete[0].task_id, 1)

    def test_filters_by_priority(self):
        """Filtering by priority returns only matching tasks."""
        high = self.controller.filter_by_priority(Priority.HIGH)
        self.assertEqual(len(high), 1)
        self.assertEqual(high[0].title, "Write quarterly report")

    def test_rejects_an_unknown_status_filter(self):
        """Filtering by a status that does not exist is an error."""
        with self.assertRaises(ValidationError):
            self.controller.filter_by_status("Nearly done")

    def test_finds_overdue_tasks_only(self):
        """Only unfinished tasks past their date count as overdue."""
        overdue = self.controller.overdue_tasks(self.today)

        self.assertEqual(len(overdue), 1)
        self.assertEqual(overdue[0].title, "Write quarterly report")

    def test_completing_a_task_removes_it_from_overdue(self):
        """Finishing an overdue task clears it from the overdue list."""
        self.controller.mark_complete(1)
        self.assertEqual(self.controller.overdue_tasks(self.today), [])

    def test_sorts_by_priority_then_by_due_date(self):
        """Urgent tasks come first, and within a priority, soonest first."""
        self.controller.create_task(
            title="Urgent call", due_date="2026-08-16",
            priority=Priority.HIGH,
        )

        ordered = self.controller.sorted_by_urgency(self.today)
        titles = [task.title for task in ordered]

        self.assertEqual(titles[0], "Write quarterly report")
        self.assertEqual(titles[1], "Urgent call")
        self.assertEqual(titles[-1], "Water the plants")

    def test_summary_counts_tasks_by_status(self):
        """The summary reports an accurate count for each status."""
        self.controller.mark_complete(1)
        self.controller.update_task(2, status=Status.IN_PROGRESS)

        stats = self.controller.statistics()

        self.assertEqual(stats["total"], 3)
        self.assertEqual(stats["complete"], 1)
        self.assertEqual(stats["in_progress"], 1)
        self.assertEqual(stats["pending"], 1)


# ======================================================================
# USE CASE 6: Editing and removing tasks
# ======================================================================

class TestEditingAndRemovingTasks(BaseControllerTest):
    """A user changes their mind about a task, or finishes with it."""

    def setUp(self):
        """Start each test with the same three known tasks."""
        super().setUp()
        self.seed_tasks()

    def test_updates_a_single_field(self):
        """Updating one field leaves the others alone."""
        original = self.controller.get_task(2)
        original_due = original.due_date

        self.controller.update_task(2, title="Book return flights")
        updated = self.controller.get_task(2)

        self.assertEqual(updated.title, "Book return flights")
        self.assertEqual(updated.due_date, original_due)

    def test_updates_several_fields_at_once(self):
        """More than one field can be changed in a single call."""
        self.controller.update_task(
            3, title="Water the garden", priority=Priority.HIGH
        )
        task = self.controller.get_task(3)

        self.assertEqual(task.title, "Water the garden")
        self.assertIs(task.priority, Priority.HIGH)

    def test_update_persists_to_the_repository(self):
        """The change is stored, not just made on a local copy."""
        self.controller.update_task(1, title="Renamed task")
        stored = self.repository.get_by_id(1)
        self.assertEqual(stored.title, "Renamed task")

    def test_rejects_an_update_with_no_fields(self):
        """Calling update with nothing to change is an error."""
        with self.assertRaises(ValidationError):
            self.controller.update_task(1)

    def test_rejects_an_update_with_an_invalid_value(self):
        """An invalid new value is refused and nothing changes."""
        with self.assertRaises(ValidationError):
            self.controller.update_task(1, title="")

        self.assertEqual(
            self.controller.get_task(1).title, "Write quarterly report"
        )

    def test_updating_a_missing_task_raises(self):
        """Updating a task that does not exist is reported clearly."""
        with self.assertRaises(TaskNotFoundError):
            self.controller.update_task(999, title="Ghost")

    def test_marks_a_task_complete(self):
        """Completing a task updates and stores its status."""
        self.assertTrue(self.controller.mark_complete(2))
        self.assertTrue(self.repository.get_by_id(2).is_complete)

    def test_marking_a_complete_task_again_returns_false(self):
        """A second completion reports that nothing changed."""
        self.controller.mark_complete(2)
        self.assertFalse(self.controller.mark_complete(2))

    def test_reopens_a_completed_task(self):
        """A completed task can be sent back to pending."""
        self.controller.mark_complete(2)
        self.assertTrue(self.controller.reopen_task(2))
        self.assertIs(
            self.controller.get_task(2).status, Status.PENDING
        )

    def test_deletes_a_task(self):
        """Deleting removes the task and lowers the count."""
        self.assertTrue(self.controller.delete_task(2))
        self.assertEqual(self.repository.count(), 2)

        with self.assertRaises(TaskNotFoundError):
            self.controller.get_task(2)

    def test_deleting_a_missing_task_raises(self):
        """Deleting a task that is not there is reported clearly."""
        with self.assertRaises(TaskNotFoundError):
            self.controller.delete_task(999)

    def test_deleting_one_task_leaves_the_others_alone(self):
        """Removing a task must not disturb the rest of the list."""
        self.controller.delete_task(2)

        remaining = [task.task_id for task in self.controller.list_tasks()]
        self.assertEqual(remaining, [1, 3])

    def test_clears_all_completed_tasks_at_once(self):
        """Tidying up removes every finished task and reports the count."""
        self.controller.mark_complete(1)
        self.controller.mark_complete(3)

        removed = self.controller.delete_completed_tasks()

        self.assertEqual(removed, 2)
        self.assertEqual(self.repository.count(), 1)
        self.assertEqual(self.controller.list_tasks()[0].task_id, 2)

    def test_clearing_completed_tasks_with_none_complete(self):
        """Tidying up with nothing to remove changes nothing."""
        self.assertEqual(self.controller.delete_completed_tasks(), 0)
        self.assertEqual(self.repository.count(), 3)


# ======================================================================
# Repository contract
# ======================================================================

class TestInMemoryRepository(unittest.TestCase):
    """The storage backend itself behaves as the contract requires."""

    def setUp(self):
        """Create an empty repository."""
        self.repository = InMemoryTaskRepository()

    def make_task(self, task_id=1, title="Task"):
        """Build a simple task for storage tests."""
        return Task(
            task_id=task_id, title=title, due_date="2026-09-01"
        )

    def test_next_id_starts_at_one_when_empty(self):
        """An empty repository issues ID 1 first."""
        self.assertEqual(self.repository.next_id(), 1)

    def test_next_id_follows_the_highest_existing_id(self):
        """IDs continue above the largest one already stored."""
        self.repository.add(self.make_task(task_id=5))
        self.assertEqual(self.repository.next_id(), 6)

    def test_get_by_id_returns_none_when_absent(self):
        """Asking for a missing task returns None, not an error."""
        self.assertIsNone(self.repository.get_by_id(99))

    def test_update_reports_false_for_a_missing_task(self):
        """Updating an absent task reports failure."""
        self.assertFalse(self.repository.update(self.make_task(99)))

    def test_delete_reports_false_for_a_missing_task(self):
        """Deleting an absent task reports failure."""
        self.assertFalse(self.repository.delete(99))

    def test_get_all_returns_tasks_in_id_order(self):
        """Tasks come back sorted by ID regardless of insertion order."""
        self.repository.add(self.make_task(task_id=3))
        self.repository.add(self.make_task(task_id=1))
        self.repository.add(self.make_task(task_id=2))

        ids = [task.task_id for task in self.repository.get_all()]
        self.assertEqual(ids, [1, 2, 3])


if __name__ == "__main__":
    unittest.main(verbosity=2)
