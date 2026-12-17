"""Blueprint registration and shared repository instances."""

from flask import Blueprint

from app.auth import get_current_user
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
    """Inject active team, team list, and signed-in user into all templates."""
    return {
        "active_team": current_team(),
        "all_teams": team_repo.all(),
        "current_user": get_current_user(user_repo),
        "all_users": user_repo.all(),
    }


from app.routes import auth_routes, status, tasks, teams  # noqa: E402, F401
