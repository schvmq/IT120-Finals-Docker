"""Demo data seeder for IT 120 Finals Project and a secondary project team."""

from datetime import date, timedelta

from app import db
from app.models import Task, Team, User, team_members


def reset_demo_data(team_repo, user_repo, task_repo):
    """Clear existing teams/tasks/users and seed fresh demo data."""
    db.session.execute(team_members.delete())
    Task.query.delete()
    Team.query.delete()
    User.query.delete()
    db.session.commit()

    today = date.today()
    finals = team_repo.create("IT 120 Finals Project")
    sacha = user_repo.add("Sacha", "sacha@example.com")
    alex = user_repo.add("Alex Santos", "alex@example.com")
    maria = user_repo.add("Maria Reyes", "maria@example.com")
    carlo = user_repo.add("Carlo Mendoza", "carlo@example.com")
    elena = user_repo.add("Elena Cruz", "elena@example.com")
    for m in (sacha, alex, maria, carlo, elena):
        team_repo.add_member(finals.id, m)
    team_repo.set_leader(finals.id, sacha.id)

    finals_tasks = [
        ("Build Flask & Repository Layer", "Implement repositories and decoupled auth.", "in_progress", "high", 1, sacha.id),
        ("Write Dockerfile & Compose Config", "Containerize Flask with Gunicorn and PostgreSQL.", "done", "high", 0, alex.id),
        ("Implement Kanban Drag-and-Drop UI", "Connect board and list view to status API.", "in_progress", "medium", 2, maria.id),
        ("Verify PostgreSQL Volume Persistence", "Test docker compose down and up -d.", "pending", "high", 2, carlo.id),
        ("Record 5-Person Demo Video", "Walk through design pattern and Docker lifecycle.", "pending", "medium", 3, elena.id),
    ]
    for title, desc, status, priority, days, uid in finals_tasks:
        task_repo.create(title=title, description=desc, status=status, priority=priority,
                         due_date=today + timedelta(days=days), assignee_id=uid, team_id=finals.id)

    campus = team_repo.create("Campus Event Portal")
    liam = user_repo.add("Liam Torres", "liam@example.com")
    nina = user_repo.add("Nina Bautista", "nina@example.com")
    for m in (sacha, liam, nina):
        team_repo.add_member(campus.id, m)
    team_repo.set_leader(campus.id, liam.id)

    campus_tasks = [
        ("Design Event Registration Form", "Build participant sign-up fields and validation.", "in_progress", "medium", 2, liam.id),
        ("Set Up Attendee Check-In List", "Prepare searchable attendee table.", "pending", "low", 5, nina.id),
        ("Review Event Schedule Page", "Confirm speaker slots and room assignments.", "done", "medium", 0, sacha.id),
    ]
    for title, desc, status, priority, days, uid in campus_tasks:
        task_repo.create(title=title, description=desc, status=status, priority=priority,
                         due_date=today + timedelta(days=days), assignee_id=uid, team_id=campus.id)

    return finals, sacha
