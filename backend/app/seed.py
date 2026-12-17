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

    # Team 1: IT 120 Finals Project (5 members including Sacha)
    finals_team = team_repo.create("IT 120 Finals Project")
    sacha = user_repo.add("Sacha", "sacha@example.com")
    alex = user_repo.add("Alex Santos", "alex@example.com")
    maria = user_repo.add("Maria Reyes", "maria@example.com")
    carlo = user_repo.add("Carlo Mendoza", "carlo@example.com")
    elena = user_repo.add("Elena Cruz", "elena@example.com")

    for member in (sacha, alex, maria, carlo, elena):
        team_repo.add_member(finals_team.id, member)

    task_repo.create(
        title="Build Flask & Repository Layer",
        description="Implement TaskRepository, TeamRepository, UserRepository, and decoupled auth.",
        status="in_progress",
        priority="high",
        due_date=today + timedelta(days=1),
        assignee_id=sacha.id,
        team_id=finals_team.id,
    )
    task_repo.create(
        title="Write Dockerfile & Compose Config",
        description="Containerize Flask with Gunicorn and PostgreSQL 16 using Docker Compose.",
        status="done",
        priority="high",
        due_date=today,
        assignee_id=alex.id,
        team_id=finals_team.id,
    )
    task_repo.create(
        title="Implement Kanban Drag-and-Drop UI",
        description="Connect board columns and grouped list view to the JSON status API.",
        status="in_progress",
        priority="medium",
        due_date=today + timedelta(days=2),
        assignee_id=maria.id,
        team_id=finals_team.id,
    )
    task_repo.create(
        title="Verify PostgreSQL Volume Persistence",
        description="Test docker compose down and up -d to confirm db_data retains records.",
        status="pending",
        priority="high",
        due_date=today + timedelta(days=2),
        assignee_id=carlo.id,
        team_id=finals_team.id,
    )
    task_repo.create(
        title="Record 5-Person Demo Video",
        description="Walk through Repository Pattern, Docker lifecycle, and live app features.",
        status="pending",
        priority="medium",
        due_date=today + timedelta(days=3),
        assignee_id=elena.id,
        team_id=finals_team.id,
    )

    # Team 2: Different project to demonstrate multi-team isolation
    campus_team = team_repo.create("Campus Event Portal")
    liam = user_repo.add("Liam Torres", "liam@example.com")
    nina = user_repo.add("Nina Bautista", "nina@example.com")

    for member in (sacha, liam, nina):
        team_repo.add_member(campus_team.id, member)

    task_repo.create(
        title="Design Event Registration Form",
        description="Build participant sign-up fields and validation rules.",
        status="in_progress",
        priority="medium",
        due_date=today + timedelta(days=2),
        assignee_id=liam.id,
        team_id=campus_team.id,
    )
    task_repo.create(
        title="Set Up Attendee Check-In List",
        description="Prepare searchable attendee table for event day.",
        status="pending",
        priority="low",
        due_date=today + timedelta(days=5),
        assignee_id=nina.id,
        team_id=campus_team.id,
    )
    task_repo.create(
        title="Review Event Schedule Page",
        description="Confirm speaker slots and room assignments.",
        status="done",
        priority="medium",
        due_date=today,
        assignee_id=sacha.id,
        team_id=campus_team.id,
    )

    return finals_team, sacha
