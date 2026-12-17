# TaskFlow — IT 120 Dockerized Task Management System

A Flask + PostgreSQL team task-management app. The source code is split into two folders while keeping the same app, Repository Pattern, database schema, Docker services, persistent volume, URL routes, Kanban board, list view, and team assignments.

## Project layout

```text
IT120-Finals-Docker/
├── frontend/
│   ├── templates/             # Jinja HTML views (index, _board, _list, login, members, task_form)
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── _board.html
│   │   ├── _list.html
│   │   ├── login.html
│   │   ├── members.html
│   │   ├── task_form.html
│   │   └── error.html
│   └── static/                # CSS and browser JavaScript
│       ├── style.css
│       ├── list.css
│       ├── board.js
│       ├── inline-forms.js
│       └── team-assignment.js
├── backend/
│   ├── app/
│   │   ├── __init__.py        # Flask app factory: points to frontend/
│   │   ├── auth.py            # Decoupled session auth & assignee-only status guard
│   │   ├── routes/            # Modular Flask routes (tasks, status, teams, auth_routes, helpers)
│   │   ├── models.py          # PostgreSQL/SQLAlchemy models
│   │   ├── migrations.py
│   │   ├── seed.py            # Demo teams/members/tasks seeder
│   │   └── repositories/      # Repository Pattern implementations
│   ├── tests/                 # 24 Flask endpoint & RBAC tests (SQLite test fixture)
│   ├── config.py
│   ├── requirements.txt
│   ├── run.py
│   └── Dockerfile
├── .dockerignore
├── .env.example
├── docker-compose.yml
└── README.md
```

### Architecture

This is a **folder and responsibility separation**, not two independent web servers. The backend uses Flask to serve HTML templates and static assets from `frontend/`. No React, Node.js, new API proxy, or second web container is needed. Browser-side JavaScript uses the existing Flask endpoints. `backend/app/__init__.py` supplies absolute frontend template/static paths, so Flask works when run from `backend/`.

- **Frontend:** server-rendered Jinja HTML, CSS, JavaScript; Kanban drag-and-drop and grouped inline task creation.
- **Backend:** Python Flask routes, SQLAlchemy models, repositories, team membership and task validation.
- **Database:** PostgreSQL 16 in the `db` Compose service; the same named `db_data` volume persists across rebuilds.

## Requirements

Docker Desktop with Docker Compose, and Git. **No host Python installation is needed** to start the app.

## Run it

At the **repository root** (the folder with `docker-compose.yml`):

```powershell
docker compose up --build -d
docker compose ps
```

Open **http://localhost:8000** and verify **http://localhost:8000/healthz**.

To see the logs:

```powershell
docker compose logs --tail=100 web
```

To stop without deleting data:

```powershell
docker compose down
```

**Do not use `docker compose down -v` unless you intend to erase saved PostgreSQL records.**

## Tests

Use the container to run the Flask tests, without installing Python on Windows:

```powershell
docker compose run --rm web sh -c "pip install pytest && python -m pytest tests -q"
```

The app's database runs in PostgreSQL; the tests configure a temporary SQLite database through Flask's test fixture.

## Repository Pattern & Decoupled Auth

Task data access lives in [`backend/app/repositories/task_repository.py`](backend/app/repositories/task_repository.py), team membership queries live in [`backend/app/repositories/team_repository.py`](backend/app/repositories/team_repository.py), and user queries live in [`backend/app/repositories/user_repository.py`](backend/app/repositories/user_repository.py). Simple session authentication and role-based access control (Team Leader task assignment, Pending-only task editing, leader-only member/team management, team-scoped visibility, and assignee-only task status updates) live in [`backend/app/auth.py`](backend/app/auth.py), decoupled from ORM models and routes. Modular Flask routes live in `backend/app/routes/`.

## Docker setup

`docker-compose.yml` remains at the repository root. The `web` image uses `backend/Dockerfile` with **root build context** so the build can copy both `backend/` and `frontend/`. `db` is PostgreSQL 16 Alpine with the original `db_data` volume and health check. The app listens on port 8000 (configurable by `WEB_PORT`).

Configuration is passed through Compose environment variables. Copy `.env.example` to `.env` for local overrides; do not commit real secrets.

Existing files in `docs/` are retained as reference documentation; some diagrams may show the earlier combined `app/` layout.
