"""Tests for simple login, self-assignment, assignee-only status updates, and demo seed."""


def test_only_assigned_user_can_update_status(client):
    client.post("/members", data={"name": "Sacha", "email": "sacha@example.com"})
    client.post("/members", data={"name": "Alex Santos", "email": "alex@example.com"})
    created = client.post("/tasks/new", data={"title": "Alex Task", "assignee_id": "2"},
                          headers={"Accept": "application/json"})
    task_id = created.json["id"]

    assert client.post(f"/api/tasks/{task_id}/status", json={"status": "in_progress"}).status_code == 403
    client.post("/login", data={"identifier": "Sacha"})
    assert client.post(f"/api/tasks/{task_id}/status", json={"status": "in_progress"}).status_code == 403
    assert client.post(f"/tasks/{task_id}/edit", data={
        "title": "Alex Task", "assignee_id": "2", "status": "done", "priority": "medium"
    }).status_code == 403

    client.post("/login", data={"identifier": "alex@example.com"})
    assert client.post(f"/api/tasks/{task_id}/status", json={"status": "done"}).status_code == 200


def test_login_and_assign_to_self(client):
    client.post("/members", data={"name": "Sacha", "email": "sacha@example.com"})
    login_res = client.post("/login", data={"identifier": "Sacha"}, follow_redirects=True)
    assert login_res.status_code == 200 and b"Signed in as Sacha" in login_res.data
    created = client.post("/tasks/new", data={"title": "Self Assigned", "assign_self": "1"}, follow_redirects=True)
    assert created.status_code == 200 and b"Self Assigned" in created.data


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
