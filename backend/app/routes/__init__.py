"""Blueprint registration and shared repository instances."""

from flask import Blueprint, jsonify, render_template, request

from app.auth import accessible_teams, can_assign_others, can_create_task, can_edit_task, can_manage_members, get_current_user, is_team_leader
from app.repositories.task_repository import TaskRepository
from app.repositories.team_repository import TeamRepository
from app.repositories.user_repository import UserRepository

main_bp = Blueprint("main", __name__)
task_repo = TaskRepository()
user_repo = UserRepository()
team_repo = TeamRepository()

from app.routes.helpers import current_team  # noqa: E402


@main_bp.app_context_processor
def inject_context():
    """Inject active team, user, and permission helpers into templates."""
    team = current_team()
    user = get_current_user(user_repo)
    return {
        "active_team": team,
        "all_teams": accessible_teams(team_repo.all(), user),
        "current_user": user,
        "all_users": user_repo.all(),
        "is_leader": is_team_leader(team, user),
        "can_create": can_create_task(team, user),
        "can_assign_others": can_assign_others(team, user),
        "can_manage_members": can_manage_members(team, user),
        "can_edit_task": can_edit_task,
    }


@main_bp.app_errorhandler(404)
def not_found(_err):
    if request.path.startswith("/api/"):
        return jsonify({"ok": False, "error": "Not found"}), 404
    return render_template("error.html", title="Task or page not found",
                           message="That task no longer exists or belongs to a different team."), 404


@main_bp.app_errorhandler(403)
def forbidden(_err):
    if request.path.startswith("/api/"):
        return jsonify({"ok": False, "error": "Forbidden"}), 403
    return render_template("error.html", title="Action not allowed",
                           message="You do not have permission to perform this action."), 403


from app.routes import auth_routes, status, tasks, teams  # noqa: E402, F401
