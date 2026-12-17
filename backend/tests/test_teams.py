"""Tests for team workspace isolation and member directory operations."""


def test_member_directory_and_assignee(client):
    response = client.post("/members", data={"name": "Alex Santos", "email": "alex@example.com"}, follow_redirects=True)
    assert response.status_code == 200 and b"Alex Santos" in response.data
    created = client.post("/tasks/new", data={
        "title": "Assigned task", "assignee_id": "1", "status": "pending", "priority": "high"
    }, headers={"Accept": "application/json"})
    assert created.status_code == 201 and created.json["ok"]
    board = client.get("/")
    assert b"Assigned task" in board.data and b"Alex Santos" in board.data


def test_member_deletion_unassigns_task_without_deleting_it(client):
    client.post("/members", data={"name": "Jamie", "email": "jamie@example.com"})
    assert client.post("/tasks/new", data={"title": "Keep this", "assignee_id": "1"},
                       headers={"Accept": "application/json"}).status_code == 201
    client.post("/members/1/delete")
    page = client.get("/")
    assert b"Keep this" in page.data and b"Unassigned" in page.data


def test_invalid_assignee_rejected(client):
    assert client.post("/tasks/new", data={"title": "Invalid", "assignee_id": "999"},
                       headers={"Accept": "application/json"}).status_code == 400


def test_projects_have_separate_tasks_and_status_changes(client):
    created = client.post("/tasks/new", data={"title": "Original project task"},
                          headers={"Accept": "application/json"})
    original_id = created.json["id"]
    client.post("/teams/new", data={"name": "Second Project"})
    assert b"Original project task" not in client.get("/").data
    assert client.post("/tasks/new", data={"title": "Second team task"},
                       headers={"Accept": "application/json"}).status_code == 201
    assert client.post(f"/api/tasks/{original_id}/status", json={"status": "done"}).status_code == 404
    client.post("/teams/1/switch")
    assert b"Original project task" in client.get("/").data
    assert b"Second team task" not in client.get("/").data


def test_project_member_assignments_are_scoped(client):
    client.post("/members", data={"name": "Unique Member", "email": "unique@example.com"})
    client.post("/teams/new", data={"name": "Another Project"})
    assert b"Unique Member" not in client.get("/members").data
    assert client.post("/tasks/new", data={"title": "Not allowed", "assignee_id": "1"}).status_code == 400
    client.post("/members", data={"name": "Unique Member", "email": "unique@example.com"})
    assert client.post("/tasks/new", data={"title": "Allowed", "assignee_id": "1"},
                       headers={"Accept": "application/json"}).status_code == 201


def test_database_health_and_project_switch(client):
    res = client.get("/healthz")
    assert res.status_code == 200 and res.json["database"] == "connected"
    assert client.post("/teams/999999/switch").status_code == 404


def test_task_creation_uses_active_team_only(client):
    client.post("/members", data={"name": "Alice", "email": "alice@example.com"})
    client.post("/teams/new", data={"name": "Design Team"})
    client.post("/members", data={"name": "Bob", "email": "bob@example.com"})
    client.post("/teams/1/switch")
    created = client.post("/tasks/new", data={"title": "Active team task", "assignee_id": "1"},
                          headers={"Accept": "application/json"})
    assert created.status_code == 201 and created.json["team_id"] == 1
    assert client.post("/tasks/new", data={"title": "Wrong team", "team_id": "2"},
                       headers={"Accept": "application/json"}).status_code == 400
    assert client.post("/tasks/new", data={"title": "Wrong assignee", "assignee_id": "2"},
                       headers={"Accept": "application/json"}).status_code == 400
