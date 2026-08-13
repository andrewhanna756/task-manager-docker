# Docker — Step by Step

Everything below runs on your machine. I wrote and checked the
Dockerfile, but I could not build it — there is no Docker in my
sandbox — so treat the first build as the real test.

**Throughout, replace `YOUR-USERNAME` with your Docker Hub username.**

---

## Part 1 — Install Docker and make an account

**1. Install Docker Desktop**

Download from **https://www.docker.com/products/docker-desktop/** and
install it. On Windows it may ask to enable WSL 2 — accept, and restart
if prompted.

**2. Start Docker Desktop** and wait until the whale icon in the system
tray stops animating. Docker commands fail with "cannot connect to the
Docker daemon" until it has finished starting.

**3. Check it works**

```powershell
docker --version
```

**4. Create a Docker Hub account** at **https://hub.docker.com** if you
do not have one. Note the username — it becomes part of your image
name and cannot be changed later.

**5. Log in from the terminal**

```powershell
docker login
```

---

## Part 2 — Build the image

**6. Open a terminal in this folder** — the one containing
`Dockerfile` and `main.py`.

```powershell
cd "C:\path\to\docker_task_manager"
```

**7. Build it**

```powershell
docker build -t YOUR-USERNAME/task-manager:1.0 .
```

The trailing `.` is not optional. It tells Docker to use the current
directory as the build context.

The first build downloads the Python base image, so expect a few
minutes. Later builds are much faster because Docker caches the layers.

**8. Confirm it exists**

```powershell
docker images
```

You should see `YOUR-USERNAME/task-manager` at around 150 MB.

---

## Part 3 — Test it locally

**9. Run it**

```powershell
docker run -it --rm YOUR-USERNAME/task-manager:1.0
```

What the flags do:

| Flag | Why it is needed |
|---|---|
| `-i` | Keeps stdin open, so the container can receive what you type |
| `-t` | Allocates a terminal, so prompts display properly |
| `--rm` | Deletes the container on exit, instead of leaving dead ones behind |

**`-it` is required for this image.** Without it the menu appears and
then the program exits immediately, because it reads EOF instead of
your input. That is not a bug in the image; it is what happens to any
interactive program with no terminal attached.

You should get the Task Manager menu. Add a task, view it, then press
`0` to exit.

**10. Test that data survives**

Run it again — the task you added is gone. That is correct: `--rm`
deleted the container and its filesystem with it.

To keep the data, mount a volume:

```powershell
docker run -it --rm -v taskdata:/data YOUR-USERNAME/task-manager:1.0
```

Add a task, exit, and run the same command again. The task is still
there, because it now lives in a Docker-managed volume rather than
inside the container.

---

## Part 4 — Push to Docker Hub

**11. Push**

```powershell
docker push YOUR-USERNAME/task-manager:1.0
```

**12. Also tag and push as `latest`**

Docker Hub assumes `latest` when no tag is given, so without this,
`docker run YOUR-USERNAME/task-manager` fails on a fresh machine —
including on Docker Playground in the next step.

```powershell
docker tag YOUR-USERNAME/task-manager:1.0 YOUR-USERNAME/task-manager:latest
docker push YOUR-USERNAME/task-manager:latest
```

**13. Check it on the website**

Go to **https://hub.docker.com/r/YOUR-USERNAME/task-manager** — both
tags should be listed.

**14. Make sure the repository is public**

On that page: **Settings** → **Make public**. A private repository
cannot be pulled by Docker Playground, or by whoever marks this.

---

## Part 5 — Prove it runs elsewhere

This is the part the task is really testing: that the image works on a
machine that is not yours.

**15. Open https://labs.play-with-docker.com** and sign in with your
Docker Hub account.

**16. Click "Start"**, then **"+ ADD NEW INSTANCE"** on the left.

**17. In the terminal that appears, pull and run your image:**

```bash
docker run -it --rm YOUR-USERNAME/task-manager:latest
```

It will download the image and start the menu. Add a task to prove it
works.

**18. Take a screenshot** showing the Playground terminal running your
container. Not required by the task, but useful evidence if anything is
queried.

Sessions expire after four hours and everything is wiped, which is
exactly why this proves the image is self-contained.

---

## Part 6 — Finish

**19. Fill in `docker1.txt`.** It currently reads:

```
https://hub.docker.com/r/YOUR-DOCKERHUB-USERNAME/task-manager
```

Replace the placeholder with your real username and save.

**20. Submit:**

- `Dockerfile`
- `docker1.txt`

---

## If something goes wrong

**"docker: command not found"** — Docker Desktop is not installed, or
the terminal was open before you installed it. Close and reopen it.

**"Cannot connect to the Docker daemon"** — Docker Desktop is not
running. Start it and wait for the whale to settle.

**"denied: requested access to the resource is denied"** — either you
are not logged in (`docker login`), or the image name does not start
with your Docker Hub username. The name is not cosmetic: Docker uses it
to decide where to push.

**The menu flashes past and the container exits** — you left off `-it`.

**"permission denied" writing the task file** — this would mean the
non-root user cannot write to `/data`. The Dockerfile chowns `/data`
before declaring it a volume specifically to avoid this; if you see it
anyway, send me the message.

---

## What the Dockerfile does, and why

Worth being able to explain, since these are the decisions a marker
would ask about.

**`python:3.12-slim`, with the version pinned.** Slim drops compilers
and headers this application never uses, taking the image from roughly
1 GB to about 150 MB. Pinning to 3.12 rather than `latest` means a
rebuild next year produces the same image instead of silently jumping
to a Python version the code has never been tested against.

**`PYTHONUNBUFFERED=1`.** The single most important line for a console
application. Python buffers its output when not attached to a terminal,
so without this the menu would sit in the buffer and the user would
face a blank screen while the program waited for input it had never
visibly asked for.

**`COPY requirements.txt` before `COPY . .`.** Docker caches each layer
and reuses it when its inputs are unchanged. Copying requirements
separately means editing a `.py` file does not invalidate the install
layer, so rebuilds skip past it. This project has no third-party
dependencies, but it is the right habit and costs nothing.

**Ownership is set before `VOLUME` is declared.** Docker discards
filesystem changes made to a directory *after* it is declared a volume.
Creating the user and chowning `/data` first is what makes the
non-root user able to write; doing it the other way round builds
cleanly and then fails at runtime with a permission error.

**A non-root user.** Containers run as root by default. If the
application were compromised, that hands an attacker root inside the
container and a much better starting point for escaping it. This
application only reads its own code and writes one file, so it gets an
unprivileged account.

**`CMD` in exec form.** The JSON array form makes `python` process 1,
so it receives signals directly. In shell form it would be wrapped by
`/bin/sh`, which does not forward `SIGTERM`, and `docker stop` would
hang for ten seconds before killing the container outright.
