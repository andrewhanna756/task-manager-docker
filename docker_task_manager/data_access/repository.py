"""The data access contract for storing tasks.

TaskRepository defines what any storage backend must be able to do. The
controller depends on this interface rather than on a concrete class,
which is what allows the application to store tasks in a file at runtime
while the unit tests use a fast in-memory implementation instead.
"""

from abc import ABC, abstractmethod


class TaskRepository(ABC):
    """The operations any task storage backend must provide."""

    @abstractmethod
    def add(self, task):
        """Store a new task. Returns the stored task."""

    @abstractmethod
    def get_all(self):
        """Return a list of every stored task."""

    @abstractmethod
    def get_by_id(self, task_id):
        """Return the task with the given ID, or None if absent."""

    @abstractmethod
    def update(self, task):
        """Overwrite the stored task that shares this task's ID.

        Returns True if a task was replaced, False if none matched.
        """

    @abstractmethod
    def delete(self, task_id):
        """Remove the task with the given ID.

        Returns True if a task was removed, False if none matched.
        """

    def next_id(self):
        """Return the next free task ID.

        The default implementation is one higher than the largest ID in
        use, which is correct for every backend that stores integer IDs.
        """
        tasks = self.get_all()
        if not tasks:
            return 1
        return max(task.task_id for task in tasks) + 1

    def count(self):
        """Return how many tasks are stored."""
        return len(self.get_all())
