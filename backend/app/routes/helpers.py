"""Shared route helpers: team scoping and task form validation."""

from datetime import date

from flask import abort, request, session

from app.auth import accessible_teams, can_assign_others, get_current_user
from app.routes import task_repo, team_repo, user_repo

STATUSES = ["pending", "in_progress", "done"]
PRIORITIES = ["low", "medium", "high"]


def current_team():
    """Return the active Team from session, scoped to teams the user can access."""
    user = get_current_user(user_repo)
    allowed = accessible_teams(team_repo.all(), user)
    if not allowed:
        abort(403)
    team_id = session.get("team_id")
    team = next((t for t in allowed if t.id == team_id), None) if isinstance(team_id, int) else None
    if not team:
        team = allowed[0]
        session["team_id"] = team.id
    return team


def scoped_task(task_id):
    """Fetch a task belonging to the active team or abort 404."""
    task = task_repo.get_by_id(task_id, team_id=current_team().id)
    if not task:
        abort(404)
    return task


def parse_task_form():
    """Validate and normalize task creation/edit form fields."""
    team = current_team()
    active_team_id = team.id
    if request.form.get("team_id", "").strip() not in ("", str(active_team_id)):
        return None, "Switch teams in the sidebar before creating a task."
    title = request.form.get("title", "").strip()
    if not title or len(title) > 150:
        return None, "Please enter a title of up to 150 characters."
    assignee = request.form.get("assigned_to", "").strip()
    if len(assignee) > 100:
        return None, "Assignee must be 100 characters or fewer."
    status = request.form.get("status", "pending")
    priority = request.form.get("priority", "medium")
    if status not in STATUSES or priority not in PRIORITIES:
        return None, "Invalid status or priority."
    raw_date = request.form.get("due_date", "").strip()
    try:
        due_date = date.fromisoformat(raw_date) if raw_date else None
    except ValueError:
        return None, "Please enter a valid due date."
    me = get_current_user(user_repo)
    assignee_raw = request.form.get("assignee_id", "").strip()
    if request.form.get("assign_self") == "1":
        if me is None:
            return None, "Sign in first to assign a task to yourself."
        assignee_raw = str(me.id)
    if not can_assign_others(team, me):
        if assignee_raw and (me is None or assignee_raw != str(me.id)):
            return None, "FORBIDDEN:Only the team leader can assign tasks to other members."
        assignee_raw = str(me.id) if me else ""
    assignee_id = None
    if assignee_raw:
        try:
            assignee_id = int(assignee_raw)
        except ValueError:
            return None, "Please select a valid team member."
        if not any(u.id == assignee_id for u in team_repo.members(active_team_id)):
            return None, "Assignee must belong to the active team."
    return {
        "assignee_id": assignee_id, "title": title,
        "description": request.form.get("description", "").strip(),
        "assigned_to": assignee, "status": status,
        "priority": priority, "due_date": due_date,
    }, None
