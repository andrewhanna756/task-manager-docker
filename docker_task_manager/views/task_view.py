"""The view: everything the user sees and types.

This is the only module that calls input() or print(). It formats data
that the controller hands it and collects raw values to hand back, but it
makes no decisions about what those values mean or what happens next.
Replacing this module with a web or desktop interface would require no
change to the models, the controller, or the data access layer.
"""

from models.enums import Priority, Status

DIVIDER = "-" * 62

MENU_OPTIONS = """
Task Manager
------------
1. Add a task
2. View all tasks
3. Update a task
4. Mark a task complete
5. Delete a task
6. Search tasks
7. View overdue tasks
8. View summary
0. Exit
"""


class TaskView:
    """Presents information to the user and collects their input."""

    # ------------------------------------------------------------------
    # Output
    # ------------------------------------------------------------------

    @staticmethod
    def show_menu():
        """Display the main menu."""
        print(MENU_OPTIONS)

    @staticmethod
    def show_message(message):
        """Display an ordinary informational message."""
        print(f"\n{message}")

    @staticmethod
    def show_error(message):
        """Display an error message."""
        print(f"\nError: {message}")

    @staticmethod
    def show_task(task):
        """Display the full detail of a single task."""
        print(DIVIDER)
        print(f"ID:          {task.task_id}")
        print(f"Title:       {task.title}")
        print(f"Description: {task.description or '(none)'}")
        print(f"Due date:    {task.due_date.isoformat()}")
        print(f"Priority:    {task.priority.value}")
        print(f"Status:      {task.status.value}")
        print(DIVIDER)

    @staticmethod
    def show_task_list(tasks, heading="Tasks"):
        """Display a list of tasks in a compact table."""
        print(f"\n{heading}")
        print(DIVIDER)

        if not tasks:
            print("There are no tasks to show.")
            print(DIVIDER)
            return

        header = f"{'ID':<5}{'Title':<26}{'Due':<13}{'Pri':<9}Status"
        print(header)
        print(DIVIDER)

        for task in tasks:
            title = task.title
            if len(title) > 24:
                title = title[:21] + "..."
            print(
                f"{task.task_id:<5}{title:<26}"
                f"{task.due_date.isoformat():<13}"
                f"{task.priority.value:<9}{task.status.value}"
            )
        print(DIVIDER)

    @staticmethod
    def show_statistics(stats):
        """Display a summary of how many tasks are in each status."""
        print(f"\nSummary")
        print(DIVIDER)
        print(f"Total tasks:  {stats['total']}")
        print(f"Pending:      {stats['pending']}")
        print(f"In progress:  {stats['in_progress']}")
        print(f"Complete:     {stats['complete']}")
        print(DIVIDER)

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    @staticmethod
    def get_menu_choice():
        """Return the raw menu choice the user typed."""
        return input("Select an option: ").strip()

    @staticmethod
    def get_text(prompt, allow_blank=False):
        """Return text typed by the user.

        Repeats the prompt until something is entered, unless blank input
        is explicitly allowed.
        """
        while True:
            value = input(f"{prompt}: ").strip()
            if value or allow_blank:
                return value
            print("This field cannot be left blank.")

    @staticmethod
    def get_task_id(prompt="Task ID"):
        """Return a task ID typed by the user, as an integer."""
        while True:
            value = input(f"{prompt}: ").strip()
            if value.isdigit() and int(value) > 0:
                return int(value)
            print("Please enter a positive whole number.")

    @staticmethod
    def get_choice_from_enum(prompt, enum_class, default=None):
        """Return a member of enum_class chosen by the user."""
        options = [member.value for member in enum_class]
        options_text = " / ".join(options)

        while True:
            suffix = f" [{default.value}]" if default else ""
            raw = input(f"{prompt} ({options_text}){suffix}: ").strip()

            if not raw and default is not None:
                return default

            for member in enum_class:
                if member.value.lower() == raw.lower():
                    return member

            print(f"Please choose one of: {options_text}.")

    @classmethod
    def get_new_task_details(cls):
        """Collect the details needed to create a task."""
        title = cls.get_text("Title")
        description = cls.get_text("Description (optional)",
                                   allow_blank=True)
        due_date = cls.get_text("Due date (YYYY-MM-DD)")
        priority = cls.get_choice_from_enum(
            "Priority", Priority, default=Priority.MEDIUM
        )
        return title, due_date, description, priority

    @classmethod
    def get_update_field(cls):
        """Ask which field of a task the user wants to change."""
        print("\nWhich field would you like to update?")
        print("  1. Title")
        print("  2. Description")
        print("  3. Due date")
        print("  4. Priority")
        print("  5. Status")
        print("  0. Cancel")
        return input("Select an option [1]: ").strip() or "1"

    @staticmethod
    def confirm(prompt):
        """Return True if the user answers yes to a yes/no question."""
        answer = input(f"{prompt} (y/n): ").strip().lower()
        return answer in ("y", "yes")

    @staticmethod
    def get_status_choice():
        """Return a Status chosen by the user."""
        return TaskView.get_choice_from_enum("New status", Status)
