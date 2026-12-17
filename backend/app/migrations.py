"""Minimal additive schema upgrade for existing Docker installations.

Flask-SQLAlchemy create_all() creates new tables but does not add columns to
an existing table. This upgrade preserves pre-existing task records.
"""
from sqlalchemy import inspect, text

from app import db


def upgrade_existing_tasks():
    inspector = inspect(db.engine)
    tables = inspector.get_table_names()
    with db.engine.begin() as connection:
        if "teams" in tables:
            team_cols = {c["name"] for c in inspector.get_columns("teams")}
            if "leader_id" not in team_cols:
                connection.execute(text("ALTER TABLE teams ADD COLUMN leader_id INTEGER REFERENCES users(id)"))
        if "tasks" in tables:
            columns = {column["name"] for column in inspector.get_columns("tasks")}
            if "assignee_id" not in columns:
                connection.execute(text("ALTER TABLE tasks ADD COLUMN assignee_id INTEGER REFERENCES users(id)"))
            if "team_id" not in columns:
                connection.execute(text("ALTER TABLE tasks ADD COLUMN team_id INTEGER REFERENCES teams(id)"))
            if "priority" not in columns:
                connection.execute(text("ALTER TABLE tasks ADD COLUMN priority VARCHAR(20) NOT NULL DEFAULT 'medium'"))
            if "due_date" not in columns:
                connection.execute(text("ALTER TABLE tasks ADD COLUMN due_date DATE"))


def ensure_default_team():
    from app.models import Team, Task, User
    team = Team.query.order_by(Team.id).first()
    initial_setup = team is None
    if initial_setup:
        team = Team(name="IT 120 Finals Project")
        db.session.add(team)
        db.session.flush()
    if initial_setup:
        for user in User.query.all():
            if not user.teams:
                team.members.append(user)
    Task.query.filter(Task.team_id.is_(None)).update({"team_id": team.id})
    db.session.commit()
