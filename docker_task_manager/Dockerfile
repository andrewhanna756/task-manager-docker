# Dockerfile for the Task Manager console application.
#
# Build:
#     docker build -t YOUR-DOCKERHUB-USERNAME/task-manager:1.0 .
#
# Run (the -it flags are required; see the note on them below):
#     docker run -it --rm YOUR-DOCKERHUB-USERNAME/task-manager:1.0
#
# Run with the task list saved outside the container:
#     docker run -it --rm -v taskdata:/data YOUR-USERNAME/task-manager:1.0


# ---------------------------------------------------------------------
# Base image
# ---------------------------------------------------------------------
# "slim" rather than the full python image: it drops compilers, docs and
# development headers that this application never uses, taking the image
# from roughly 1 GB down to about 150 MB. A smaller image pulls faster
# and has less installed software to be vulnerable.
#
# The version is pinned to 3.12 rather than using "latest", so a rebuild
# next year produces the same image rather than silently jumping to a
# Python version the code has never been tested against.
FROM python:3.12-slim

# ---------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------

# Do not buffer stdout.
#
# This one is essential for a console application. Python buffers its
# output when it is not attached to a terminal, so without this the menu
# would sit in the buffer and the user would face a blank screen while
# the program waited for input it had never visibly asked for.
ENV PYTHONUNBUFFERED=1

# Do not write .pyc files. They are of no use in a container that is
# thrown away, and they only add to the image size.
ENV PYTHONDONTWRITEBYTECODE=1

# Where the task list is stored. Points at /data, which is where the
# volume is mounted below.
ENV TASK_DATA_FILE=/data/tasks.txt

# ---------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------

WORKDIR /app

# Copy requirements on its own first, before the rest of the source.
#
# Docker caches each layer and reuses it when its inputs have not
# changed. Copying requirements separately means that editing a .py file
# does not invalidate the install layer, so rebuilds skip straight past
# it. This project has no third-party dependencies, but the pattern is
# kept because it is the right habit and costs nothing.
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Now the application itself.
COPY . .

# ---------------------------------------------------------------------
# Non-root user and persistent storage
# ---------------------------------------------------------------------
# The order of these instructions matters, and getting it wrong produces
# a container that builds cleanly and then fails at runtime.
#
# Docker discards any filesystem change made to a directory *after* that
# directory has been declared a VOLUME. So the user must be created and
# /data handed to them BEFORE the VOLUME line. Declaring the volume
# first and chowning afterwards would silently throw the ownership away,
# leaving the application unable to write its own task file.
#
# Running as a non-root user matters because containers run as root by
# default. If this application were ever compromised, that would hand an
# attacker root inside the container and a far better starting point for
# escaping it. The application only needs to read its own code and write
# one file, so it gets an unprivileged account.
RUN useradd --create-home --shell /bin/bash appuser \
    && mkdir -p /data \
    && chown -R appuser:appuser /app /data

# Declared only now that the ownership is correct.
#
# A container's filesystem is discarded when the container is removed.
# Marking /data as a volume means the task list can outlive the
# container, provided something is mounted there at run time.
VOLUME ["/data"]

USER appuser

# ---------------------------------------------------------------------
# Start the application
# ---------------------------------------------------------------------
# Exec form (a JSON array) rather than shell form. Exec form makes
# python process 1 inside the container, so it receives signals
# directly. In shell form it would be wrapped by /bin/sh, which does not
# forward SIGTERM, and "docker stop" would hang for ten seconds before
# killing the container outright.
CMD ["python", "main.py"]
