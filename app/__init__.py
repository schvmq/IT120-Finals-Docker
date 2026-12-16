from flask import Flask
from flask_sqlalchemy import SQLAlchemy

from config import Config

db = SQLAlchemy()


def create_app():
    app = Flask(__name__)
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
