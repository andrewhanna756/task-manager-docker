"""Entry point for the task manager application.

This module wires the three layers together and runs the menu loop. It is
deliberately thin: it decides which controller method a menu choice maps
to, and hands any resulting error to the view for display.

Run the application with:

    python main.py
"""

import os

from controllers.task_controller import TaskController
from data_access.file_repository import FileTaskRepository
from exceptions import TaskManagerError
from models.enums import Priority, Status
from views.task_view import TaskView

# Where tasks are stored.
#
# Read from the environment so the path can be pointed at a mounted
# volume when running in a container. A container's own filesystem is
# discarded when it is removed, so without this the task list would be
# lost every time the container stopped.
DATA_FILE = os.environ.get("TASK_DATA_FILE", "tasks.txt")


def add_task(controller, view):
    """Collect details from the user and create a task."""
    title, due_date, description, priority = view.get_new_task_details()
    task = controller.create_task(
        title=title,
        due_date=due_date,
        description=description,
        priority=priority,
    )
    view.show_message(f"Task {task.task_id} created.")


def view_tasks(controller, view):
    """Display every task."""
    view.show_task_list(controller.list_tasks(), heading="All tasks")


def update_task(controller, view):
    """Update a single field of an existing task."""
    task_id = view.get_task_id()
    task = controller.get_task(task_id)
    view.show_task(task)

    choice = view.get_update_field()
    fields = {}

    if choice == "1":
        fields["title"] = view.get_text("New title")
    elif choice == "2":
        fields["description"] = view.get_text(
            "New description", allow_blank=True
        )
    elif choice == "3":
        fields["due_date"] = view.get_text("New due date (YYYY-MM-DD)")
    elif choice == "4":
        fields["priority"] = view.get_choice_from_enum(
            "New priority", Priority
        )
    elif choice == "5":
        fields["status"] = view.get_choice_from_enum("New status", Status)
    elif choice == "0":
        view.show_message("Update cancelled.")
        return
    else:
        view.show_error("That is not a valid option.")
        return

    controller.update_task(task_id, **fields)
    view.show_message("Task updated.")


def complete_task(controller, view):
    """Mark a task as complete."""
    task_id = view.get_task_id()
    if controller.mark_complete(task_id):
        view.show_message(f"Task {task_id} marked complete.")
    else:
        view.show_message(f"Task {task_id} was already complete.")


def delete_task(controller, view):
    """Delete a task after confirming with the user."""
    task_id = view.get_task_id()
    task = controller.get_task(task_id)
    view.show_task(task)

    if not view.confirm(f"Delete task {task_id}?"):
        view.show_message("Deletion cancelled.")
        return

    controller.delete_task(task_id)
    view.show_message(f"Task {task_id} deleted.")


def search_tasks(controller, view):
    """Search tasks by keyword."""
    keyword = view.get_text("Search for")
    results = controller.search_tasks(keyword)
    view.show_task_list(results, heading=f"Results for '{keyword}'")


def overdue_tasks(controller, view):
    """Display every overdue task."""
    view.show_task_list(controller.overdue_tasks(), heading="Overdue")


def show_summary(controller, view):
    """Display a count of tasks by status."""
    view.show_statistics(controller.statistics())


MENU_ACTIONS = {
    "1": add_task,
    "2": view_tasks,
    "3": update_task,
    "4": complete_task,
    "5": delete_task,
    "6": search_tasks,
    "7": overdue_tasks,
    "8": show_summary,
}


def main():
    """Run the menu loop until the user chooses to exit."""
    repository = FileTaskRepository(DATA_FILE)
    controller = TaskController(repository)
    view = TaskView()

    while True:
        view.show_menu()
        choice = view.get_menu_choice()

        if choice == "0":
            view.show_message("Goodbye.")
            break

        action = MENU_ACTIONS.get(choice)
        if action is None:
            view.show_error("That is not a valid menu option.")
            continue

        try:
            action(controller, view)
        except TaskManagerError as error:
            view.show_error(str(error))


if __name__ == "__main__":
    main()
