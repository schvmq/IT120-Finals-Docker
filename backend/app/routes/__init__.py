"""Blueprint registration and shared repository instances."""

from flask import Blueprint

from app.auth import can_create_task, can_edit_task, get_current_user, is_team_leader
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
        "all_teams": team_repo.all(),
        "current_user": user,
        "all_users": user_repo.all(),
        "is_leader": is_team_leader(team, user),
        "can_create": can_create_task(team, user),
        "can_edit_task": can_edit_task,
    }


from app.routes import auth_routes, status, tasks, teams  # noqa: E402, F401
