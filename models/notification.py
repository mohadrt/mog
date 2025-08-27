from app import db
from datetime import datetime
import enum

class NotificationType(enum.Enum):
    TASK_ASSIGNED = "تم تعيين مهمة جديدة"
    TASK_UPDATED = "تم تحديث حالة المهمة"
    TASK_COMPLETED = "تم إنجاز المهمة"
    TASK_POSTPONED = "تم تأجيل المهمة"
    TEAM_ASSIGNED = "تم تعيينك في فريق"

class NotificationStatus(enum.Enum):
    UNREAD = "غير مقروءة"
    READ = "مقروءة"
    DISMISSED = "مرفوضة"

class Notification(db.Model):
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.Enum(NotificationType), nullable=False)
    status = db.Column(db.Enum(NotificationStatus), default=NotificationStatus.UNREAD)

    # التواريخ
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    read_at = db.Column(db.DateTime)

    # العلاقات
    recipient_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'))

    def mark_as_read(self):
        self.status = NotificationStatus.READ
        self.read_at = datetime.utcnow()
        db.session.commit()

    def dismiss(self):
        self.status = NotificationStatus.DISMISSED
        db.session.commit()

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'message': self.message,
            'notification_type': self.notification_type.value,
            'status': self.status.value,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'read_at': self.read_at.isoformat() if self.read_at else None,
            'recipient': self.recipient.name if self.recipient else None,
            'task': self.task.title if self.task else None
        }

    def __repr__(self):
        return f'<Notification {self.title}>'
