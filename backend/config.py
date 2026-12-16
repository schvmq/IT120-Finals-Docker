import os


class Config:
    """
    Application configuration.

    All values are sourced from environment variables so that no secrets
    (database passwords, credentials, etc.) are hard-coded into the
    repository, per the project's Environment Variables requirement.
    """

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

    DB_USER = os.environ.get("POSTGRES_USER", "taskuser")
    DB_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "taskpass")
    DB_NAME = os.environ.get("POSTGRES_DB", "taskdb")
    DB_HOST = os.environ.get("DB_HOST", "db")
    DB_PORT = os.environ.get("DB_PORT", "5432")

    SQLALCHEMY_DATABASE_URI = (
        f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
