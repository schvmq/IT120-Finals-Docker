from datetime import datetime

from app import db


class Task(db.Model):
    """Domain model for a task. Knows nothing about how it is persisted —
    that responsibility belongs entirely to TaskRepository."""

    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    assigned_to = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Task {self.id} {self.title!r} status={self.status}>"
