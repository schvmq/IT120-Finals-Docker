"""Repository Pattern: all Task persistence and queries live in this class."""

from typing import List, Optional

from sqlalchemy import or_

from app import db
from app.models import Task, User


class TaskRepository:
    """Centralizes task data access so routes do not depend on ORM queries."""

    def get_all(self) -> List[Task]:
        return Task.query.order_by(Task.created_at.desc(), Task.id.desc()).all()

    def get_by_id(self, task_id: int) -> Optional[Task]:
        return db.session.get(Task, task_id)

    def search(self, query="", status="", priority="", sort="newest") -> List[Task]:
        statement = db.select(Task)
        if query:
            term = f"%{query}%"
            statement = statement.where(or_(
                Task.title.ilike(term),
                Task.description.ilike(term),
                Task.assigned_to.ilike(term),
                Task.assignee.has(User.name.ilike(term)),
            ))
        if status in ("pending", "in_progress", "done"):
            statement = statement.where(Task.status == status)
        if priority in ("low", "medium", "high"):
            statement = statement.where(Task.priority == priority)
        if sort == "due":
            statement = statement.order_by(Task.due_date.is_(None), Task.due_date.asc(), Task.created_at.desc())
        elif sort == "oldest":
            statement = statement.order_by(Task.created_at.asc(), Task.id.asc())
        elif sort == "priority":
            statement = statement.order_by(
                db.case((Task.priority == "high", 0), (Task.priority == "medium", 1), else_=2),
                Task.created_at.desc(),
            )
        else:
            statement = statement.order_by(Task.created_at.desc(), Task.id.desc())
        return db.session.execute(statement).scalars().all()

    def create(self, title: str, description="", assigned_to="", status="pending",
               priority="medium", due_date=None, assignee_id=None) -> Task:
        task = Task(
            title=title, description=description, assigned_to=assigned_to,
            status=status, priority=priority, due_date=due_date, assignee_id=assignee_id,
        )
        db.session.add(task)
        db.session.commit()
        return task

    def update(self, task_id: int, **fields) -> Optional[Task]:
        task = self.get_by_id(task_id)
        if task is None:
            return None
        allowed = {"title", "description", "assigned_to", "assignee_id", "status", "priority", "due_date"}
        for key, value in fields.items():
            if key in allowed:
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
        return self.search(status=status)

    def get_stats(self):
        tasks = self.get_all()
        today = __import__("datetime").date.today()
        return {
            "total": len(tasks),
            "pending": sum(t.status == "pending" for t in tasks),
            "in_progress": sum(t.status == "in_progress" for t in tasks),
            "done": sum(t.status == "done" for t in tasks),
            "overdue": sum(bool(t.due_date and t.due_date < today and t.status != "done") for t in tasks),
        }
