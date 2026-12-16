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
    assert b"Task overview" in response.data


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
