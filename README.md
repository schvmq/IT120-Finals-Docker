# Task Management System — Dockerized

IT 120 (Integrative Programming and Technologies 2) Final Project —
Containerization and Deployment of a Web-Based System Using Docker.

A simple task management web app (create, assign, track status of tasks)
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
