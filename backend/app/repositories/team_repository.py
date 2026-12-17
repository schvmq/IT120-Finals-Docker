"""Project/team data access via Repository Pattern."""
from app import db
from app.models import Team, Task

class TeamRepository:
    def all(self):
        return Team.query.order_by(Team.id).all()

    def get(self, team_id):
        return db.session.get(Team, team_id)

    def create(self, name, leader_id=None):
        team = Team(name=name, leader_id=leader_id)
        db.session.add(team)
        db.session.commit()
        return team

    def set_leader(self, team_id, leader_id):
        team = self.get(team_id)
        if team is None:
            return None
        team.leader_id = leader_id
        db.session.commit()
        return team

    def members(self, team_id):
        team = self.get(team_id)
        return sorted(team.members, key=lambda m: m.name.lower()) if team else []

    def add_member(self, team_id, member):
        team = self.get(team_id)
        if team and member not in team.members:
            team.members.append(member)
            db.session.commit()

    def remove_member(self, team_id, member):
        team = self.get(team_id)
        if not team or member not in team.members:
            return False
        Task.query.filter_by(team_id=team_id, assignee_id=member.id).update({"assignee_id": None})
        team.members.remove(member)
        db.session.commit()
        return True

    def delete(self, team_id):
        team = self.get(team_id)
        if team is None:
            return False
        Task.query.filter_by(team_id=team_id).delete()
        team.members.clear()
        db.session.delete(team)
        db.session.commit()
        return True
