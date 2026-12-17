"""Decoupled session authentication and role-based task authorization helpers."""

from flask import session


def get_current_user(user_repo):
    """Return the currently signed-in User, or None if not logged in."""
    user_id = session.get("user_id")
    return user_repo.get(user_id) if isinstance(user_id, int) else None


def login_user(user):
    """Persist the signed-in user's ID in the Flask session."""
    session["user_id"] = user.id


def logout_user():
    """Clear the signed-in user from the Flask session."""
    session.pop("user_id", None)


def is_team_leader(team, user) -> bool:
    """Return True if user is the designated leader of the team."""
    return bool(user is not None and team is not None and team.leader_id == user.id)


def can_create_task(team, user) -> bool:
    """Any signed-in team member (or leader) can create tasks."""
    if team is None:
        return False
    return team.leader_id is None or (user is not None and user in team.members)


def can_assign_others(team, user) -> bool:
    """Only the team leader may assign tasks to other members."""
    if team is None:
        return False
    return team.leader_id is None or is_team_leader(team, user)


def can_edit_task(task, team, user) -> bool:
    """Team leader may edit a task only before it is marked in_progress/done."""
    if task is None or team is None or task.status != "pending":
        return False
    return team.leader_id is None or is_team_leader(team, user)


def can_update_task_status(task, user) -> bool:
    """Only the team member assigned to a task may change its status."""
    return bool(user is not None and task is not None and task.assignee_id == user.id)
