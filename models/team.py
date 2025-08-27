from app import db
from datetime import datetime

class Team(db.Model):
    __tablename__ = 'teams'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # العلاقات
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'))
    member_id = db.Column(db.Integer, db.ForeignKey('users.id'))

    # دالة للتحقق من وجود فريقين للمهمة
    @staticmethod
    def get_team_members(task_id):
        return Team.query.filter_by(task_id=task_id).all()

    # دالة لإضافة عضو للفريق
    @staticmethod
    def add_member(task_id, member_id):
        # التحقق من أن العضو ليس بالفعل في الفريق
        existing_member = Team.query.filter_by(task_id=task_id, member_id=member_id).first()
        if not existing_member:
            team_member = Team(task_id=task_id, member_id=member_id)
            db.session.add(team_member)
            db.session.commit()
            return team_member
        return existing_member

    # دالة لإزالة عضو من الفريق
    @staticmethod
    def remove_member(task_id, member_id):
        team_member = Team.query.filter_by(task_id=task_id, member_id=member_id).first()
        if team_member:
            db.session.delete(team_member)
            db.session.commit()
            return True
        return False

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'task_id': self.task_id,
            'member': self.team_member.to_dict() if self.team_member else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f'<Team {self.name}>'
