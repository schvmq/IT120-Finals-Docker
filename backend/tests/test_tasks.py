"""Regression tests for task creation, searching, validation, and persistence."""
import pytest

from app import create_app, db
from app.models import Task


@pytest.fixture
def client(monkeypatch, tmp_path):
    import app as app_module
    from config import Config

    monkeypatch.setattr(Config, "SQLALCHEMY_DATABASE_URI", f"sqlite:///{tmp_path / 'tasks.db'}")
    test_app = create_app()
    test_app.config.update(TESTING=True)
    with test_app.test_client() as client:
        yield client
    with test_app.app_context():
        db.session.remove()


def test_empty_workspace(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"IT 120 Finals Project" in response.data


def test_create_and_filter(client):
    response = client.post("/tasks/new", data={
        "title": "Prepare slides", "description": "IT120", "assigned_to": "Alex",
        "status": "pending", "priority": "high", "due_date": "2026-12-20",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Prepare slides" in response.data
    assert b"High priority" in response.data
    response = client.get("/?q=Alex&priority=high")
    assert b"Prepare slides" in response.data
    response = client.get("/?q=missing")
    assert b"Prepare slides" not in response.data


def test_edit_and_status(client):
    client.post("/members", data={"name": "Sacha", "email": "sacha@example.com"})
    client.post("/login", data={"user_id": "1"})
    client.post("/tasks/new", data={"title": "Initial", "assignee_id": "1"})
    client.post("/tasks/1/edit", data={
        "title": "Updated", "assignee_id": "1", "status": "in_progress", "priority": "medium",
    })
    response = client.get("/?status=in_progress")
    assert b"Updated" in response.data
    client.post("/tasks/1/status", data={"status": "done"})
    response = client.get("/?status=done")
    assert b"Updated" in response.data


def test_invalid_input(client):
    response = client.post("/tasks/new", data={"title": "  "})
    assert response.status_code == 400
    response = client.post("/tasks/new", data={"title": "Test", "priority": "invalid"})
    assert response.status_code == 400


def test_delete(client):
    client.post("/tasks/new", data={"title": "Delete me"})
    client.post("/tasks/1/delete")
    assert b"Delete me" not in client.get("/").data


def test_health(client):
    assert client.get("/healthz").json["status"] == "ok"


def test_member_directory_and_assignee(client):
    response = client.post("/members", data={"name": "Alex Santos", "email": "alex@example.com"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"Alex Santos" in response.data

    created = client.post("/tasks/new", data={
        "title": "Assigned task", "assignee_id": "1", "status": "pending", "priority": "high"
    }, headers={"Accept": "application/json"})
    assert created.status_code == 201
    assert created.json["ok"]
    board = client.get("/")
    assert b"Assigned task" in board.data
    assert b"Alex Santos" in board.data
    assert b'name="assignee_id"' in board.data


def test_drag_drop_api_persists_status(client):
    client.post("/members", data={"name": "Sacha", "email": "sacha@example.com"})
    client.post("/login", data={"user_id": "1"})
    created = client.post("/tasks/new", data={"title": "Move me", "assignee_id": "1"}, headers={"Accept": "application/json"})
    task_id = created.json["id"]
    update = client.post(f"/api/tasks/{task_id}/status", json={"status": "in_progress"})
    assert update.status_code == 200
    assert update.json["ok"] is True
    assert b"Move me" in client.get("/?status=in_progress").data
    assert client.post(f"/api/tasks/{task_id}/status", json={"status": "invalid"}).status_code == 400
    assert client.post("/api/tasks/987654/status", json={"status": "done"}).status_code == 404


def test_member_deletion_unassigns_task_without_deleting_it(client):
    client.post("/members", data={"name": "Jamie", "email": "jamie@example.com"})
    response = client.post("/tasks/new", data={"title": "Keep this", "assignee_id": "1"}, headers={"Accept": "application/json"})
    assert response.status_code == 201
    client.post("/members/1/delete")
    page = client.get("/")
    assert b"Keep this" in page.data
    assert b"Unassigned" in page.data


def test_invalid_assignee_rejected(client):
    response = client.post("/tasks/new", data={"title": "Invalid", "assignee_id": "999"}, headers={"Accept": "application/json"})
    assert response.status_code == 400


def test_projects_have_separate_tasks_and_status_changes(client):
    created = client.post("/tasks/new", data={"title": "Original project task"}, headers={"Accept": "application/json"})
    assert created.status_code == 201
    original_id = created.json["id"]
    client.post("/teams/new", data={"name": "Second Project"})
    assert b"Original project task" not in client.get("/").data
    new_task = client.post("/tasks/new", data={"title": "Second team task"},
                           headers={"Accept": "application/json"})
    assert new_task.status_code == 201
    assert client.post(f"/api/tasks/{original_id}/status", json={"status": "done"}).status_code == 404
    client.post("/teams/1/switch")
    assert b"Original project task" in client.get("/").data
    assert b"Second team task" not in client.get("/").data


def test_project_member_assignments_are_scoped(client):
    client.post("/members", data={"name": "Unique Member", "email": "unique@example.com"})
    client.post("/teams/new", data={"name": "Another Project"})
    assert b"Unique Member" not in client.get("/members").data
    bad = client.post("/tasks/new", data={"title": "Not allowed", "assignee_id": "1"})
    assert bad.status_code == 400
    client.post("/members", data={"name": "Unique Member", "email": "unique@example.com"})
    allowed = client.post("/tasks/new", data={"title": "Allowed", "assignee_id": "1"},
                          headers={"Accept": "application/json"})
    assert allowed.status_code == 201


def test_database_health_and_project_switch(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json["database"] == "connected"
    assert client.post("/teams/999999/switch").status_code == 404


def test_task_creation_uses_active_team_only(client):
    client.post("/members", data={"name": "Alice", "email": "alice@example.com"})
    client.post("/teams/new", data={"name": "Design Team"})
    client.post("/members", data={"name": "Bob", "email": "bob@example.com"})
    client.post("/teams/1/switch")

    created = client.post("/tasks/new", data={"title": "Active team task", "assignee_id": "1"},
                          headers={"Accept": "application/json"})
    assert created.status_code == 201
    assert created.json["team_id"] == 1
    assert b"Active team task" in client.get("/").data

    wrong_team = client.post("/tasks/new", data={"title": "Wrong team", "team_id": "2"},
                             headers={"Accept": "application/json"})
    assert wrong_team.status_code == 400
    wrong_assignee = client.post("/tasks/new", data={"title": "Wrong assignee", "assignee_id": "2"},
                                 headers={"Accept": "application/json"})
    assert wrong_assignee.status_code == 400
    assert b"Wrong team" not in client.get("/").data

    client.post("/teams/2/switch")
    assert b"Active team task" not in client.get("/").data
    page = client.get("/")
    assert b'data-team-picker' not in page.data


def test_member_api_only_returns_selected_team(client):
    client.post("/members", data={"name": "Alice", "email": "alice@example.com"})
    client.post("/teams/new", data={"name": "Support Team"})
    client.post("/members", data={"name": "Bob", "email": "bob@example.com"})
    one = client.get("/api/teams/1/members")
    two = client.get("/api/teams/2/members")
    assert [m["name"] for m in one.json["members"]] == ["Alice"]
    assert [m["name"] for m in two.json["members"]] == ["Bob"]
    assert client.get("/api/teams/9999/members").status_code == 404


def test_edit_cannot_transfer_task_to_another_team(client):
    created = client.post("/tasks/new", data={"title": "Locked to team"}, headers={"Accept": "application/json"})
    task_id = created.json["id"]
    client.post("/teams/new", data={"name": "Another"})
    client.post("/teams/1/switch")
    response = client.post(f"/tasks/{task_id}/edit", data={"title": "Transfer attempt", "team_id": "2"})
    assert response.status_code == 400
    assert b"Locked to team" in client.get("/").data


def test_deadline_dashboard_counts(client):
    from datetime import date, timedelta
    from app.repositories.task_repository import TaskRepository
    today = date.today()
    repo = TaskRepository()
    with client.application.app_context():
        team_id = 1
        repo.create("Today", due_date=today, team_id=team_id)
        repo.create("Soon", due_date=today + timedelta(days=3), team_id=team_id)
        repo.create("Later", due_date=today + timedelta(days=4), team_id=team_id)
        repo.create("Overdue", due_date=today - timedelta(days=2), team_id=team_id)
        repo.create("Finished today", due_date=today, status="done", team_id=team_id)
        stats = repo.get_stats(team_id)
        assert stats["total"] == 5
        assert stats["due_today"] == 1
        assert stats["due_soon"] == 2  # includes today and +3 days
        assert stats["overdue"] == 1
    page = client.get("/")
    assert b"Due today or within the next 3 days" in page.data
    assert b"Due Soon" in page.data
    assert b"Due today or within the next 3 days" in page.data
    assert b"Overdue</span>" in page.data


def test_team_directory_tabs_stay_on_members_page(client):
    client.post("/teams/new", data={"name": "Creative Team"})
    response = client.post("/teams/1/switch", data={"return_to": "members"})
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/members")
    page = client.get("/members")
    assert page.status_code == 200
    assert b"IT 120 Finals Project members" in page.data
    assert b'name="return_to" value="members"' in page.data
    dashboard = client.post("/teams/2/switch")
    assert dashboard.headers["Location"].endswith("/")


def test_list_view_contains_inline_create_for_each_status(client):
    page = client.get("/?view=list")
    assert page.status_code == 200
    assert b'data-inline-form="list-pending"' in page.data
    assert b'data-inline-form="list-in_progress"' in page.data
    assert b'data-inline-form="list-done"' in page.data
    assert b'href="/tasks/new"' not in page.data


def test_inline_list_task_persists_to_correct_status(client):
    created = client.post("/tasks/new", data={
        "title": "List inline task", "status": "in_progress", "priority": "high"
    }, headers={"Accept": "application/json"})
    assert created.status_code == 201
    page = client.get("/?view=list")
    assert b"List inline task" in page.data
    assert b"High" in page.data


def test_only_assigned_user_can_update_status(client):
    client.post("/members", data={"name": "Sacha", "email": "sacha@example.com"})
    client.post("/members", data={"name": "Alex Santos", "email": "alex@example.com"})
    created = client.post("/tasks/new", data={"title": "Alex Task", "assignee_id": "2"}, headers={"Accept": "application/json"})
    task_id = created.json["id"]

    # Logged out: blocked
    assert client.post(f"/api/tasks/{task_id}/status", json={"status": "in_progress"}).status_code == 403

    # Signed in as Sacha (not assignee): blocked
    client.post("/login", data={"identifier": "Sacha"})
    assert client.post(f"/api/tasks/{task_id}/status", json={"status": "in_progress"}).status_code == 403
    assert client.post(f"/tasks/{task_id}/edit", data={"title": "Alex Task", "assignee_id": "2", "status": "done", "priority": "medium"}).status_code == 403

    # Signed in as Alex Santos (assignee): allowed
    client.post("/login", data={"identifier": "alex@example.com"})
    assert client.post(f"/api/tasks/{task_id}/status", json={"status": "done"}).status_code == 200


def test_login_and_assign_to_self(client):
    client.post("/members", data={"name": "Sacha", "email": "sacha@example.com"})
    login_res = client.post("/login", data={"identifier": "Sacha"}, follow_redirects=True)
    assert login_res.status_code == 200
    assert b"Signed in as Sacha" in login_res.data

    created = client.post("/tasks/new", data={"title": "Self Assigned", "assign_self": "1"}, follow_redirects=True)
    assert created.status_code == 200
    assert b"Self Assigned" in created.data
    assert b"Sacha" in created.data


def test_seed_demo_data(client):
    from app.repositories.task_repository import TaskRepository
    from app.repositories.team_repository import TeamRepository
    from app.repositories.user_repository import UserRepository
    from app.seed import reset_demo_data

    with client.application.app_context():
        finals_team, sacha = reset_demo_data(TeamRepository(), UserRepository(), TaskRepository())
        assert finals_team.name == "IT 120 Finals Project"
        assert sacha.name == "Sacha"
        assert len(TeamRepository().all()) == 2
        assert len(TeamRepository().members(finals_team.id)) == 5
        assert len(TaskRepository().get_all(finals_team.id)) == 5
