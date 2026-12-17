"""Team-member persistence layer."""
from app import db
from app.models import User, Task

class UserRepository:
    def all(self):
        return User.query.order_by(User.name.asc()).all()

    def get(self, member_id):
        return db.session.get(User, member_id)

    def find_by_identifier(self, identifier):
        term = (identifier or "").strip().lower()
        if not term:
            return None
        return User.query.filter(
            db.or_(db.func.lower(User.name) == term, db.func.lower(User.email) == term)
        ).first()

    def add(self, name, email=None):
        member = User(name=name, email=email)
        db.session.add(member)
        db.session.commit()
        return member

    def remove(self, member_id):
        member = self.get(member_id)
        if member is None:
            return False
        Task.query.filter_by(assignee_id=member_id).update({"assignee_id": None})
        db.session.delete(member)
        db.session.commit()
        return True
