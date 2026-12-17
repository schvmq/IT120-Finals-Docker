"""Tests for dashboard deadline stats, team tabs, and grouped list views."""

from datetime import date, timedelta


def test_member_api_only_returns_selected_team(client):
    client.post("/members", data={"name": "Team One User", "email": "one@example.com"})
    client.post("/teams/new", data={"name": "Team Two"})
    client.post("/members", data={"name": "Team Two User", "email": "two@example.com"})
    team1 = client.get("/api/teams/1/members").json
    team2 = client.get("/api/teams/2/members").json
    assert [m["name"] for m in team1["members"]] == ["Team One User"]
    assert [m["name"] for m in team2["members"]] == ["Team Two User"]


def test_edit_cannot_transfer_task_to_another_team(client):
    client.post("/members", data={"name": "Alice", "email": "alice@example.com"})
    created = client.post("/tasks/new", data={"title": "Keep in team 1", "assignee_id": "1"},
                          headers={"Accept": "application/json"})
    task_id = created.json["id"]
    client.post("/teams/new", data={"name": "Team Two"})
    client.post("/members", data={"name": "Bob", "email": "bob@example.com"})
    assert client.post(f"/tasks/{task_id}/edit", data={"title": "Hijack", "assignee_id": "2"}).status_code == 404
    client.post("/teams/1/switch")
    assert client.post(f"/tasks/{task_id}/edit", data={"title": "Bad assignee", "assignee_id": "2"}).status_code == 400


def test_deadline_dashboard_counts(client):
    from app.repositories.task_repository import TaskRepository
    today = date.today()
    repo = TaskRepository()
    with client.application.app_context():
        repo.create("Today", due_date=today, team_id=1)
        repo.create("Soon", due_date=today + timedelta(days=3), team_id=1)
        repo.create("Later", due_date=today + timedelta(days=4), team_id=1)
        repo.create("Overdue", due_date=today - timedelta(days=2), team_id=1)
        repo.create("Finished today", due_date=today, status="done", team_id=1)
        stats = repo.get_stats(1)
        assert stats["total"] == 5 and stats["due_today"] == 1
        assert stats["due_soon"] == 2 and stats["overdue"] == 1
    page = client.get("/")
    assert b"Due today or within the next 3 days" in page.data and b"Due Soon" in page.data


def test_team_directory_tabs_stay_on_members_page(client):
    client.post("/teams/new", data={"name": "Creative Team"})
    response = client.post("/teams/1/switch", data={"return_to": "members"})
    assert response.status_code == 302 and response.headers["Location"].endswith("/members")
    page = client.get("/members")
    assert b"IT 120 Finals Project members" in page.data and b'name="return_to" value="members"' in page.data
    assert client.post("/teams/2/switch").headers["Location"].endswith("/")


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
    assert b"List inline task" in page.data and b"High" in page.data
