# Task Manager

A console task manager built to the design produced in the Software
Design task. Tasks are stored in a plain text file so that data survives
between runs.

---

## 1. Virtual environment

A virtual environment keeps this project's packages separate from the
system Python installation, so that two projects needing different
versions of the same package cannot break each other.

`venv` was chosen as the tool because it ships with Python itself (3.3
and later), needs no extra installation, and is the approach the Python
documentation recommends for a project of this size. Heavier tools such
as Poetry or Pipenv add lock files and dependency resolution that this
project, with no runtime dependencies at all, would not benefit from.

### Create and activate

```bash
# 1. Create the environment (once, in the project root)
python3 -m venv venv

# 2. Activate it
source venv/bin/activate          # macOS / Linux
venv\Scripts\activate             # Windows (cmd)
venv\Scripts\Activate.ps1         # Windows (PowerShell)

# 3. Install the development tools
pip install -r requirements-dev.txt

# 4. When finished
deactivate
```

Once activated, the shell prompt is prefixed with `(venv)`, and `python`
and `pip` refer to the environment's copies rather than the system ones.

The `venv/` directory itself is excluded from linting in `.flake8` and
should not be committed to version control.

---

## 2. PEP 8 linting

Linting is integrated using **flake8**, configured through the `.flake8`
file in the project root. flake8 was chosen because it bundles three
complementary checkers in one command:

| Component   | What it catches                                  |
|-------------|--------------------------------------------------|
| pycodestyle | PEP 8 style rules (spacing, line length, blanks) |
| pyflakes    | Real errors: unused imports, undefined names     |
| mccabe      | Functions that have grown too complex            |

### Running the linter

```bash
flake8 .                    # check the whole project
flake8 models/task.py       # check a single file
```

### Configuration choices

The full reasoning is in the comments of `.flake8`, but in summary:

- **`max-line-length = 79`** — PEP 8's stated limit, kept rather than
  raised. A hard 79-character limit is a useful pressure toward
  extracting long expressions into named variables.
- **`max-complexity = 10`** — flags any function with too many branches,
  which usually means it is doing more than one job.
- **`W503` ignored** — PEP 8 was revised to *recommend* breaking before
  binary operators, but flake8 still flags that style by default. The
  opposing rule `W504` is left enabled so the codebase stays consistent.
- **`E203` ignored** — fires incorrectly on slice colons, where PEP 8
  treats the colon as an operator deserving space on both sides.
- **No blanket ignores for the tests** — the test modules are held to
  exactly the same standard as the application code.

---

## 3. Architecture

The application follows the MVC structure from the design task, with the
data access layer separated out behind an interface.

```
main.py                        wiring and the menu loop
exceptions.py                  the error hierarchy

models/
    enums.py                   Status and Priority
    validators.py              pure validation functions
    task.py                    the Task model
    user.py                    the User model, roles, password hashing

data_access/
    repository.py              TaskRepository (abstract interface)
    file_repository.py         stores tasks in a text file
    memory_repository.py       stores tasks in memory (used by tests)

controllers/
    task_controller.py         coordinates models and storage

views/
    task_view.py               all input() and print() calls

tests/
    test_task_model.py         use cases 1-3
    test_task_controller.py    use cases 4-6
    test_user_model.py         use case 7
```

### One change from the original design

The design had `TaskController` talking directly to `FileHandler`. That
would have meant every controller test writing real files to disk.

The implementation instead defines an abstract `TaskRepository`, which
`FileTaskRepository` and `InMemoryTaskRepository` both implement. The
controller is given a repository when it is constructed, so the
application injects the file-backed one while the tests inject the
in-memory one. This is what allows the test suite to cover the entire
controller layer without touching the file system, as the task requires.

---

## 4. Running the application

```bash
python main.py
```

Tasks are written to `tasks.txt` in the working directory. The file is
created automatically on first use.

---

## 5. Running the tests

```bash
python -m unittest discover -s tests -t .        # quiet
python -m unittest discover -s tests -t . -v     # verbose
```

The suite contains 80 tests across seven use cases:

| Use case                                    | Tested in                 |
|---------------------------------------------|---------------------------|
| 1. Creating a task, rejecting bad data      | `test_task_model.py`      |
| 2. Saving and reloading without data loss   | `test_task_model.py`      |
| 3. Completing tasks and tracking deadlines  | `test_task_model.py`      |
| 4. Adding tasks to the list                 | `test_task_controller.py` |
| 5. Searching, filtering and sorting         | `test_task_controller.py` |
| 6. Editing and removing tasks               | `test_task_controller.py` |
| 7. Accounts and password checking           | `test_user_model.py`      |

No test reads or writes a file. Model and validator tests need no
storage at all, and controller tests use `InMemoryTaskRepository`.

---

## 6. Dependencies

`requirements.txt` contains no packages: the application is built
entirely on the standard library. `requirements-dev.txt` contains
flake8, which is needed only when working on the code.
