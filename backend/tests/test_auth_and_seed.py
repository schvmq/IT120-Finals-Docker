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
        assert finals_team.leader_id == sacha.id
        assert sacha.name == "Sacha"
        assert len(TeamRepository().all()) == 2
        assert len(TeamRepository().members(finals_team.id)) == 5
        assert len(TaskRepository().get_all(finals_team.id)) == 5


def test_team_leader_create_and_edit_lock_rules(client):
    from app.repositories.task_repository import TaskRepository
    from app.repositories.team_repository import TeamRepository
    from app.repositories.user_repository import UserRepository
    from app.seed import reset_demo_data

    with client.application.app_context():
        reset_demo_data(TeamRepository(), UserRepository(), TaskRepository())

    # Logged out user cannot create tasks when team has a leader
    assert client.post("/tasks/new", data={"title": "Anon"}, headers={"Accept": "application/json"}).status_code == 403

    # Non-leader (Alex Santos) CAN create a task for himself, but CANNOT assign to Carlo (id=4)
    client.post("/login", data={"identifier": "Alex Santos"})
    self_task = client.post("/tasks/new", data={"title": "Alex Self Task"}, headers={"Accept": "application/json"})
    assert self_task.status_code == 201
    assert client.post("/tasks/new", data={"title": "Blocked", "assignee_id": "4"}, headers={"Accept": "application/json"}).status_code == 403

    # Leader (Sacha) can create/assign a pending task to Carlo
    client.post("/login", data={"identifier": "Sacha"})
    created = client.post("/tasks/new", data={"title": "Leader Task", "assignee_id": "4"},
                          headers={"Accept": "application/json"})
    assert created.status_code == 201
    tid = created.json["id"]

    # Leader cannot change status of Carlo's task, but CAN edit details while pending
    assert client.post(f"/api/tasks/{tid}/status", json={"status": "in_progress"}).status_code == 403
    assert client.post(f"/tasks/{tid}/edit", data={"title": "Leader Edited", "assignee_id": "4", "status": "pending", "priority": "high"}).status_code == 302

    # Assignee (Carlo) marks it in_progress; leader can no longer edit it
    client.post("/login", data={"identifier": "Carlo Mendoza"})
    assert client.post(f"/api/tasks/{tid}/status", json={"status": "in_progress"}).status_code == 200
    client.post("/login", data={"identifier": "Sacha"})
    assert client.post(f"/tasks/{tid}/edit", data={"title": "Too Late", "assignee_id": "4", "status": "in_progress", "priority": "low"}).status_code == 403

    # Team-level RBAC: Alex Santos is not in Campus Event Portal (team 2)
    client.post("/login", data={"identifier": "Alex Santos"})
    assert b"Campus Event Portal" not in client.get("/").data
    assert client.post("/teams/2/switch").status_code == 403
    assert client.get("/api/teams/2/members").status_code == 403
    # Non-leader Alex Santos cannot add or remove members
    assert client.post("/members", data={"name": "Blocked Member"}).status_code == 403
    assert client.post("/members/3/delete").status_code == 403
    # Sacha IS in both teams and is leader of team 1
    client.post("/login", data={"identifier": "Sacha"})
    assert b"Campus Event Portal" in client.get("/").data
    assert client.post("/members/5/delete").status_code == 302
    # Non-leader Sacha cannot delete Campus Event Portal (team 2), but Liam Torres (leader) CAN
    assert client.post("/teams/2/delete").status_code == 403
    client.post("/login", data={"identifier": "Liam Torres"})
    assert client.post("/teams/2/delete").status_code == 302
    assert len(TeamRepository().all()) == 1
