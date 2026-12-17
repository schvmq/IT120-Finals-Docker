"""Tests for task CRUD, filtering, validation, and drag-and-drop status API."""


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
    assert b"Prepare slides" in client.get("/?q=Alex&priority=high").data
    assert b"Prepare slides" not in client.get("/?q=missing").data


def test_edit_and_status(client):
    client.post("/members", data={"name": "Sacha", "email": "sacha@example.com"})
    client.post("/login", data={"user_id": "1"})
    client.post("/tasks/new", data={"title": "Initial", "assignee_id": "1"})
    client.post("/tasks/1/edit", data={
        "title": "Updated", "assignee_id": "1", "status": "in_progress", "priority": "medium",
    })
    assert b"Updated" in client.get("/?status=in_progress").data
    client.post("/tasks/1/status", data={"status": "done"})
    assert b"Updated" in client.get("/?status=done").data


def test_invalid_input(client):
    assert client.post("/tasks/new", data={"title": "  "}).status_code == 400
    assert client.post("/tasks/new", data={"title": "Test", "priority": "invalid"}).status_code == 400


def test_delete(client):
    client.post("/tasks/new", data={"title": "Delete me"})
    client.post("/tasks/1/delete")
    assert b"Delete me" not in client.get("/").data


def test_health(client):
    assert client.get("/healthz").json["status"] == "ok"


def test_drag_drop_api_persists_status(client):
    client.post("/members", data={"name": "Sacha", "email": "sacha@example.com"})
    client.post("/login", data={"user_id": "1"})
    created = client.post("/tasks/new", data={"title": "Move me", "assignee_id": "1"},
                          headers={"Accept": "application/json"})
    task_id = created.json["id"]
    update = client.post(f"/api/tasks/{task_id}/status", json={"status": "in_progress"})
    assert update.status_code == 200 and update.json["ok"] is True
    assert b"Move me" in client.get("/?status=in_progress").data
    assert client.post(f"/api/tasks/{task_id}/status", json={"status": "invalid"}).status_code == 400
    assert client.post("/api/tasks/987654/status", json={"status": "done"}).status_code == 404
