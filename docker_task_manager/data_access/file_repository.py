"""A file-based implementation of the task storage contract.

Tasks are stored as one delimited line per task in a plain text file.
Because a text file cannot update or delete a single line in place, the
update and delete operations read the whole file, change the list in
memory, and rewrite the file.

Writes go to a temporary file which then replaces the original. This
means that if the program is interrupted part-way through a write, the
existing data file is left untouched rather than half-overwritten.
"""

import os
import tempfile

from data_access.repository import TaskRepository
from exceptions import StorageError, ValidationError
from models.task import Task

DEFAULT_DATA_FILE = "tasks.txt"
ENCODING = "utf-8"


class FileTaskRepository(TaskRepository):
    """Stores tasks as delimited lines in a plain text file."""

    def __init__(self, file_path=DEFAULT_DATA_FILE):
        """Create the repository for the given file path."""
        self._file_path = file_path

    @property
    def file_path(self):
        """Return the path of the data file being used."""
        return self._file_path

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _read_lines(self):
        """Return the non-blank lines of the data file.

        A missing file is treated as an empty task list rather than an
        error, so the application works on its very first run.
        """
        if not os.path.exists(self._file_path):
            return []

        try:
            with open(self._file_path, "r", encoding=ENCODING) as handle:
                return [line for line in handle if line.strip()]
        except OSError as error:
            raise StorageError(
                f"Could not read '{self._file_path}': {error}"
            ) from error

    def _write_all(self, tasks):
        """Write every task to the data file, replacing its contents."""
        directory = os.path.dirname(os.path.abspath(self._file_path))

        try:
            handle = tempfile.NamedTemporaryFile(
                mode="w",
                encoding=ENCODING,
                dir=directory,
                delete=False,
                suffix=".tmp",
            )
            with handle:
                for task in tasks:
                    handle.write(task.to_record() + "\n")
            os.replace(handle.name, self._file_path)
        except OSError as error:
            raise StorageError(
                f"Could not write to '{self._file_path}': {error}"
            ) from error

    # ------------------------------------------------------------------
    # TaskRepository interface
    # ------------------------------------------------------------------

    def get_all(self):
        """Return every stored task, ordered by task ID.

        Lines that cannot be parsed are skipped rather than aborting the
        load, so one corrupt record does not make the whole file
        unreadable.
        """
        tasks = []
        for line in self._read_lines():
            try:
                tasks.append(Task.from_record(line))
            except ValidationError:
                continue
        return sorted(tasks, key=lambda task: task.task_id)

    def get_by_id(self, task_id):
        """Return the task with the given ID, or None if absent."""
        for task in self.get_all():
            if task.task_id == task_id:
                return task
        return None

    def add(self, task):
        """Append a new task to the data file and return it."""
        try:
            with open(self._file_path, "a", encoding=ENCODING) as handle:
                handle.write(task.to_record() + "\n")
        except OSError as error:
            raise StorageError(
                f"Could not write to '{self._file_path}': {error}"
            ) from error
        return task

    def update(self, task):
        """Rewrite the file with the given task replacing its old copy."""
        tasks = self.get_all()
        replaced = False

        for index, existing in enumerate(tasks):
            if existing.task_id == task.task_id:
                tasks[index] = task
                replaced = True
                break

        if not replaced:
            return False

        self._write_all(tasks)
        return True

    def delete(self, task_id):
        """Rewrite the file with the given task removed."""
        tasks = self.get_all()
        remaining = [task for task in tasks if task.task_id != task_id]

        if len(remaining) == len(tasks):
            return False

        self._write_all(remaining)
        return True
