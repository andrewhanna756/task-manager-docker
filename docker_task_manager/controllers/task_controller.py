"""The controller: coordinates the view, the models and the repository.

The controller receives already-typed values from the view, validates
them, performs the requested operation against the model layer, and
persists the result through whichever repository it was given. It never
prints anything and never reads input; it returns values or raises an
exception, and leaves presentation entirely to the view.

Because the repository is supplied when the controller is constructed
(dependency injection), the unit tests can pass an in-memory repository
and exercise all of this logic without touching the file system.
"""

from datetime import date

from exceptions import TaskNotFoundError, ValidationError
from models.enums import Priority, Status
from models.task import Task


class TaskController:
    """Applies task management operations to a repository."""

    def __init__(self, repository):
        """Create the controller with the storage backend to use."""
        self._repository = repository

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------

    def create_task(self, title, due_date, description="",
                    priority=Priority.MEDIUM):
        """Create, store and return a new task.

        The task ID is allocated by the repository, so the caller never
        has to pick one. Raises ValidationError if any field is invalid.
        """
        task = Task(
            task_id=self._repository.next_id(),
            title=title,
            due_date=due_date,
            description=description,
            priority=priority,
        )
        return self._repository.add(task)

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def list_tasks(self):
        """Return every task, ordered by task ID."""
        return self._repository.get_all()

    def get_task(self, task_id):
        """Return the task with the given ID.

        Raises TaskNotFoundError if no such task exists, so callers do
        not have to check for None before using the result.
        """
        task = self._repository.get_by_id(task_id)
        if task is None:
            raise TaskNotFoundError(f"No task found with ID {task_id}.")
        return task

    def search_tasks(self, keyword):
        """Return every task whose title or description holds keyword."""
        return [
            task for task in self._repository.get_all()
            if task.matches(keyword)
        ]

    def filter_by_status(self, status):
        """Return every task currently in the given status."""
        wanted = Status.from_string(status)
        return [
            task for task in self._repository.get_all()
            if task.status is wanted
        ]

    def filter_by_priority(self, priority):
        """Return every task at the given priority."""
        wanted = Priority.from_string(priority)
        return [
            task for task in self._repository.get_all()
            if task.priority is wanted
        ]

    def overdue_tasks(self, today=None):
        """Return every unfinished task whose due date has passed."""
        reference = today if today is not None else date.today()
        return [
            task for task in self._repository.get_all()
            if task.is_overdue(reference)
        ]

    def sorted_by_urgency(self, today=None):
        """Return tasks ordered by priority, then by soonest due date."""
        reference = today if today is not None else date.today()
        return sorted(
            self._repository.get_all(),
            key=lambda task: (
                -task.priority.rank,
                task.days_until_due(reference),
            ),
        )

    def statistics(self):
        """Return a summary count of tasks by status."""
        tasks = self._repository.get_all()
        return {
            "total": len(tasks),
            "pending": sum(
                1 for task in tasks if task.status is Status.PENDING
            ),
            "in_progress": sum(
                1 for task in tasks if task.status is Status.IN_PROGRESS
            ),
            "complete": sum(1 for task in tasks if task.is_complete),
        }

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update_task(self, task_id, title=None, description=None,
                    due_date=None, priority=None, status=None):
        """Update one or more fields of an existing task.

        Only the fields that are supplied are changed. Raises
        TaskNotFoundError if the task does not exist, ValidationError if
        no field was supplied or if any supplied value is invalid.
        """
        task = self.get_task(task_id)

        supplied = [title, description, due_date, priority, status]
        if all(value is None for value in supplied):
            raise ValidationError("No fields were supplied to update.")

        if title is not None:
            task.set_title(title)
        if description is not None:
            task.set_description(description)
        if due_date is not None:
            task.set_due_date(due_date)
        if priority is not None:
            task.set_priority(priority)
        if status is not None:
            task.set_status(status)

        self._repository.update(task)
        return task

    def mark_complete(self, task_id):
        """Mark a task complete and persist the change.

        Returns True if the task changed, False if it was already
        complete. Raises TaskNotFoundError if the task does not exist.
        """
        task = self.get_task(task_id)
        changed = task.mark_complete()
        if changed:
            self._repository.update(task)
        return changed

    def reopen_task(self, task_id):
        """Move a completed task back to pending and persist it."""
        task = self.get_task(task_id)
        changed = task.reopen()
        if changed:
            self._repository.update(task)
        return changed

    # ------------------------------------------------------------------
    # Delete
    # ------------------------------------------------------------------

    def delete_task(self, task_id):
        """Delete a task by ID.

        Returns True when the task was removed. Raises TaskNotFoundError
        if no task with that ID exists.
        """
        if not self._repository.delete(task_id):
            raise TaskNotFoundError(f"No task found with ID {task_id}.")
        return True

    def delete_completed_tasks(self):
        """Delete every completed task and return how many were removed."""
        completed = [
            task for task in self._repository.get_all() if task.is_complete
        ]
        for task in completed:
            self._repository.delete(task.task_id)
        return len(completed)
