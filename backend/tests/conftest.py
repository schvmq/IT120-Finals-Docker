"""Shared pytest fixtures for TaskFlow backend tests."""

import pytest

from app import create_app, db


@pytest.fixture
def client(monkeypatch, tmp_path):
    from config import Config

    monkeypatch.setattr(Config, "SQLALCHEMY_DATABASE_URI", f"sqlite:///{tmp_path / 'tasks.db'}")
    test_app = create_app()
    test_app.config.update(TESTING=True)
    with test_app.test_client() as client:
        yield client
    with test_app.app_context():
        db.session.remove()
