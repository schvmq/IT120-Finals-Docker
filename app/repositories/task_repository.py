"""
Repository Pattern
------------------
TaskRepository is the ONLY place in the application that talks to the
database. Routes and any future business-logic layer call methods on
this class instead of touching SQLAlchemy sessions or writing queries
directly.

Why this matters for this project:
  - Business logic (app/routes.py) has no idea whether the data lives in
    PostgreSQL, MySQL, an in-memory list, or a mock used in a unit test.
  - All data-access code for "tasks" is centralized in one class, so a
    change to how tasks are stored/queried only touches this file.
  - It is trivial to swap in a FakeTaskRepository for testing without a
    real database connection.
"""

from typing import List, Optional

from app import db
from app.models import Task


class TaskRepository:
    """Encapsulates all CRUD operations for the Task entity."""

    def get_all(self) -> List[Task]:
        return Task.query.order_by(Task.created_at.desc()).all()

    def get_by_id(self, task_id: int) -> Optional[Task]:
        return Task.query.get(task_id)

    def create(self, title: str, description: str, assigned_to: str, status: str = "pending") -> Task:
        task = Task(
            title=title,
            description=description,
            assigned_to=assigned_to,
            status=status,
        )
        db.session.add(task)
        db.session.commit()
        return task

    def update(self, task_id: int, **fields) -> Optional[Task]:
        task = self.get_by_id(task_id)
        if task is None:
            return None
        for key, value in fields.items():
            if hasattr(task, key):
                setattr(task, key, value)
        db.session.commit()
        return task

    def delete(self, task_id: int) -> bool:
        task = self.get_by_id(task_id)
        if task is None:
            return False
        db.session.delete(task)
        db.session.commit()
        return True

    def filter_by_status(self, status: str) -> List[Task]:
        return Task.query.filter_by(status=status).order_by(Task.created_at.desc()).all()
