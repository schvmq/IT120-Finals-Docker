from datetime import date, datetime

from app import db


team_members = db.Table("team_members",
    db.Column("team_id", db.Integer, db.ForeignKey("teams.id"), primary_key=True),
    db.Column("user_id", db.Integer, db.ForeignKey("users.id"), primary_key=True))


class Team(db.Model):
    __tablename__ = "teams"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    leader_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    leader = db.relationship("User", foreign_keys=[leader_id])
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    members = db.relationship("User", secondary=team_members, backref="teams")


class User(db.Model):
    """Persistent team-member directory."""
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Task(db.Model):
    """Task domain model. Persistence is managed through TaskRepository."""

    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    assigned_to = db.Column(db.String(100), nullable=True)
    team_id = db.Column(db.Integer, db.ForeignKey("teams.id"), nullable=True)
    team = db.relationship("Team", backref="tasks")
    assignee_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    assignee = db.relationship("User", backref="tasks")
    status = db.Column(db.String(20), nullable=False, default="pending")
    priority = db.Column(db.String(20), nullable=False, default="medium")
    due_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def is_overdue(self):
        return bool(self.due_date and self.due_date < date.today() and self.status != "done")

    def __repr__(self):
        return f"<Task {self.id} {self.title!r} status={self.status}>"
