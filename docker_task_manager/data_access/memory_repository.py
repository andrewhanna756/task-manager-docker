"""An in-memory implementation of the task storage contract.

This backend keeps tasks in a dictionary and never touches the disk. It
exists so the unit tests can exercise the controller's logic without
depending on the file system, which keeps those tests fast and removes a
source of flakiness that has nothing to do with the code being tested.
"""

from data_access.repository import TaskRepository


class InMemoryTaskRepository(TaskRepository):
    """Stores tasks in a dictionary keyed by task ID."""

    def __init__(self, tasks=None):
        """Create the repository, optionally seeded with tasks."""
        self._tasks = {}
        if tasks:
            for task in tasks:
                self._tasks[task.task_id] = task

    def add(self, task):
        """Store a new task and return it."""
        self._tasks[task.task_id] = task
        return task

    def get_all(self):
        """Return every stored task, ordered by task ID."""
        return [self._tasks[key] for key in sorted(self._tasks)]

    def get_by_id(self, task_id):
        """Return the task with the given ID, or None if absent."""
        return self._tasks.get(task_id)

    def update(self, task):
        """Replace the stored task sharing this task's ID."""
        if task.task_id not in self._tasks:
            return False
        self._tasks[task.task_id] = task
        return True

    def delete(self, task_id):
        """Remove the task with the given ID."""
        if task_id not in self._tasks:
            return False
        del self._tasks[task_id]
        return True
