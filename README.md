# Task Management System — Dockerized

IT 120 (Integrative Programming and Technologies 2) Final Project —
Containerization and Deployment of a Web-Based System Using Docker.

A task management web app (Kanban workflow, inline creation, assignment, and tracking)
built with **Flask** and **PostgreSQL**, packaged and run with **Docker**
and **Docker Compose**. The application implements the **Repository
Design Pattern** to separate data-access logic from business logic.

## Tech Stack

- Python 3.12 / Flask 3 (web application, server-rendered templates)
- PostgreSQL 16 (database)
- SQLAlchemy (ORM)
- Gunicorn (production WSGI server inside the container)
- Docker & Docker Compose

## Software Design Pattern: Repository Pattern

All database access for tasks is centralized in
[`app/repositories/task_repository.py`](app/repositories/task_repository.py).
Routes in `app/routes.py` call `TaskRepository` methods
(`get_all`, `create`, `update`, `delete`, `filter_by_status`) and never
touch SQLAlchemy queries directly. See `docs/documentation.md` (or the
generated PDF) for the full write-up, diagram, and rationale required by
the project brief.

## Project Structure

```
.
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── models.py            # Task SQLAlchemy model
│   ├── routes.py            # Routes / controllers (business logic)
│   ├── repositories/
│   │   └── task_repository.py  # Repository Pattern implementation
│   ├── templates/           # Jinja2 templates
│   └── static/style.css
├── docs/
│   └── documentation.md     # Project documentation (source for the PDF)
├── config.py                 # Reads all config from environment variables
├── run.py                    # App entry point
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## Prerequisites

- Docker Desktop (or Docker Engine + Docker Compose plugin) installed and running
- Git

## Setup & Run

1. Clone the repository and enter the project folder:
   ```bash
   git clone <your-repo-url>
   cd <repo-folder>
   ```

2. Copy the example environment file and adjust values if you want:
   ```bash
   cp .env.example .env
   ```
   `.env` is git-ignored — no secrets are committed to the repository.

3. Build the images and start both services (web + database):
   ```bash
   docker compose up --build -d
   ```

4. Open the app in your browser:
   ```
   http://localhost:8000
   ```

5. Check that everything is healthy:
   ```bash
   docker compose ps
   curl http://localhost:8000/healthz
   ```

## Stopping / Cleaning Up

```bash
docker compose down            # stop containers, keep data volume
docker compose down -v         # stop containers AND delete the database volume
```

## Useful Docker Commands (for the demonstration)

| Purpose                     | Command                                      |
|------------------------------|-----------------------------------------------|
| Check Docker version         | `docker --version`                            |
| Check Compose version        | `docker compose version`                      |
| Build the image              | `docker build -t task-mgmt-web .`             |
| List images                  | `docker images`                               |
| Build & run via Compose      | `docker compose up --build -d`                |
| List running containers      | `docker ps`                                   |
| List all containers          | `docker ps -a`                                |
| View web app logs            | `docker logs task-mgmt-web`                   |
| View Compose logs (both)     | `docker compose logs -f`                      |
| Inspect a container          | `docker inspect task-mgmt-web`                |
| Stop a container             | `docker stop task-mgmt-web`                   |
| Start a container            | `docker start task-mgmt-web`                  |
| Remove a container           | `docker rm task-mgmt-web`                     |
| Stop Compose services        | `docker compose down`                         |

## Environment Variables

| Variable             | Purpose                              | Default (dev only) |
|----------------------|----------------------------------------|---------------------|
| `SECRET_KEY`         | Flask session secret                  | `dev-secret-key-change-me` |
| `POSTGRES_USER`      | Database username                     | `taskuser` |
| `POSTGRES_PASSWORD`  | Database password                     | `taskpass` |
| `POSTGRES_DB`        | Database name                         | `taskdb` |
| `WEB_PORT`           | Host port mapped to the app container | `8000` |

No passwords or secret keys are hard-coded in the source — all of the
above are read from the environment (see `config.py`) and supplied via
`.env` / `docker-compose.yml`, which is the project's Environment
Variables requirement.

## Data Persistence

PostgreSQL data is persisted in the named Docker volume `db_data`
(declared in `docker-compose.yml`), so task data survives
`docker compose down` / container restarts. Run `docker compose down -v`
only if you intentionally want to wipe the database.

## Group / Submission Notes

- Design pattern used: **Repository Pattern** (see `docs/documentation.md`)
- Multi-container setup: `web` (Flask app) + `db` (PostgreSQL), connected
  over the default Compose network, with the web app reachable from the
  host via the mapped port.
- Remember to also produce: screenshots of `docker build`, `docker ps`,
  the running app in a browser, and a demonstration video uploaded to
  YouTube (Public or Unlisted) per the submission requirements.


## Kanban Board and Team Members

The workspace offers a Kanban board with **To do**, **In progress**, and **Completed** columns, along with a list view, priority and due-date tracking, filtering, and search.

- Open **Team members** in the sidebar to add people to the database. These are stored in the PostgreSQL `users` table.
- Use **＋ Add task** under any Kanban column to create a task without leaving the board. New tasks inherit that column's status.
- Select a registered team member in the assignment dropdown. Tasks use the `tasks.assignee_id` foreign key.
- Drag a card to another column to update its status. The change is persisted by `POST /api/tasks/<task_id>/status`.
- You may also use the task's status dropdown, which is accessible without drag-and-drop.
- Removing a member clears their task assignments without deleting their tasks.
- Existing legacy text assignees remain visible until reassigned.

**Scope:** Team members are saved database records, **not authenticated user accounts**. There is no login, password, or role-based access control. Use the app in a trusted local demonstration environment.

For an existing database, the application applies an additive schema upgrade at startup for `assignee_id`, `priority`, and `due_date`. Do not run `docker compose down -v` unless you explicitly intend to erase the PostgreSQL data volume.

## Verification

From the project root after installing development dependencies:

```bash
pip install -r requirements.txt pytest
python -m pytest tests -q
```

For the Docker demo:

```bash
docker compose up --build -d
docker compose ps
docker compose logs web
```

Then open `http://localhost:8000`. Add a member and a task, drag the task to In Progress, refresh the browser, and check that the status and assignment persist.


## Project workspaces

Select a project using the sidebar project switcher. Create new projects from the Team members page. Task lists, board columns, metrics, and assignment choices are separated by project. The same person can belong to multiple projects after being added to each membership list.

On an existing database, the default **General Project** receives existing tasks and members. Migration is additive and retains the PostgreSQL Docker volume. The project switcher uses a signed Flask session, not user authentication: all project boards are accessible to anyone who can access this local demo.

## Check PostgreSQL persistence

Run these commands from the project root:

```powershell
docker compose ps
docker compose exec web python -c "from run import app; from app import db; from sqlalchemy import text; ctx=app.app_context(); ctx.push(); print('DB result:', db.session.execute(text('SELECT 1')).scalar()); ctx.pop()"
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT id, name FROM teams;"'
```

Then create a project and task in the browser, restart with `docker compose down` followed by `docker compose up -d`, and confirm both remain visible. Do **not** add `-v` to `docker compose down` unless intentionally deleting all persisted database records.
