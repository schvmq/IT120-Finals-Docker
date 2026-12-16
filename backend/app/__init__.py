from pathlib import Path

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

from config import Config

db = SQLAlchemy()


def create_app():
    # HTML/CSS/JS are kept in the independent frontend directory, while
    # Flask routes, models, repositories and tests live in backend/.
    workspace_root = Path(__file__).resolve().parents[2]
    app = Flask(
        __name__,
        template_folder=str(workspace_root / "frontend" / "templates"),
        static_folder=str(workspace_root / "frontend" / "static"),
        static_url_path="/static",
    )
    app.config.from_object(Config)
    db.init_app(app)

    from app.routes import main_bp
    app.register_blueprint(main_bp)

    with app.app_context():
        db.create_all()
        from app.migrations import upgrade_existing_tasks
        upgrade_existing_tasks()
        from app.migrations import ensure_default_team
        ensure_default_team()

    return app
