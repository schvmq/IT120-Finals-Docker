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
    assert b"General Project" in response.data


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
    client.post("/tasks/new", data={"title": "Initial"})
    client.post("/tasks/1/edit", data={
        "title": "Updated", "status": "in_progress", "priority": "medium",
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
    created = client.post("/tasks/new", data={"title": "Move me"}, headers={"Accept": "application/json"})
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
    client.post("/members", data={"name": "Alex", "email": "alex@example.com"})
    client.post("/teams/new", data={"name": "Another Project"})
    assert b"Alex" not in client.get("/members").data
    bad = client.post("/tasks/new", data={"title": "Not allowed", "assignee_id": "1"})
    assert bad.status_code == 400
    client.post("/members", data={"name": "Alex", "email": "alex@example.com"})
    allowed = client.post("/tasks/new", data={"title": "Allowed", "assignee_id": "1"},
                          headers={"Accept": "application/json"})
    assert allowed.status_code == 201


def test_database_health_and_project_switch(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json["database"] == "connected"
    assert client.post("/teams/999999/switch").status_code == 404
