from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, index=True, nullable=False)
    email = db.Column(db.String(120), unique=True, index=True, nullable=False)
    password_hash = db.Column(db.String(128))
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # admin, supervisor, technician
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    # العلاقات
    created_tasks = db.relationship('Task', backref='creator', lazy='dynamic', foreign_keys='Task.creator_id')
    assigned_tasks = db.relationship('Task', backref='technician', lazy='dynamic', foreign_keys='Task.technician_id')
    team_memberships = db.relationship('Team', backref='team_member', lazy='dynamic', foreign_keys='Team.member_id')
    notifications = db.relationship('Notification', backref='recipient', lazy='dynamic')
    locations = db.relationship('TechnicianLocation', backref='technician', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.role == 'admin'

    def is_supervisor(self):
        return self.role == 'supervisor'

    def is_technician(self):
        return self.role == 'technician'

    def get_active_tasks(self):
        return self.assigned_tasks.filter_by(status='قيد التنفيذ').all()

    def get_completed_tasks(self):
        return self.assigned_tasks.filter_by(status='مُنجز').all()

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'name': self.name,
            'role': self.role,
            'phone': self.phone,
            'is_active': self.is_active
        }

    def __repr__(self):
        return f'<User {self.username}>'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))
