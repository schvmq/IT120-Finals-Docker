"""Decoupled session authentication and task-status authorization helpers."""

from flask import session


def get_current_user(user_repo):
    """Return the currently signed-in User, or None if not logged in."""
    user_id = session.get("user_id")
    if not isinstance(user_id, int):
        return None
    return user_repo.get(user_id)


def login_user(user):
    """Persist the signed-in user's ID in the Flask session."""
    session["user_id"] = user.id


def logout_user():
    """Clear the signed-in user from the Flask session."""
    session.pop("user_id", None)


def can_update_task_status(task, user) -> bool:
    """Only the team member assigned to a task may change its status."""
    return bool(user is not None and task is not None and task.assignee_id == user.id)
