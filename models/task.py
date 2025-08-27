from app import db
from datetime import datetime
from enum import Enum

class TaskStatus(Enum):
    RECEIVED = "تم استلام المهمة"
    IN_PROGRESS = "قيد التنفيذ"
    COMPLETED = "مُنجز"
    POSTPONED = "مؤجل ليوم الغد"

class TaskPriority(Enum):
    VERY_URGENT = "عاجل جدًا"
    URGENT = "ضروري"
    NORMAL = "عادي"

class TaskType(Enum):
    INTERNET_OUTAGE = "انقطاع الإنترنت"
    POWER_DOWN = "إنزال باور (Power Down)"
    CABLE_CUT = "قطع في الكيبل"
    ROUTER_RESET = "إعادة تهيئة راوتر (Router Reset/Test)"
    NEW_EXTENSION = "أعمال تمديد جديدة"

class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    task_type = db.Column(db.Enum(TaskType), nullable=False)
    priority = db.Column(db.Enum(TaskPriority), nullable=False, default=TaskPriority.NORMAL)
    status = db.Column(db.Enum(TaskStatus), nullable=False, default=TaskStatus.RECEIVED)

    # الموقع
    location_name = db.Column(db.String(200), nullable=False)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    address = db.Column(db.Text)

    # التواريخ
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    scheduled_date = db.Column(db.DateTime)
    completed_date = db.Column(db.DateTime)

    # العلاقات
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    technician_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'))

    # التقرير الفني
    report_details = db.Column(db.Text)
    issues_encountered = db.Column(db.Text)
    time_spent = db.Column(db.String(50))  # بالساعات والدقائق
    tools_used = db.Column(db.Text)

    def set_status(self, status):
        self.status = status
        if status == TaskStatus.COMPLETED:
            self.completed_date = datetime.utcnow()
        elif status == TaskStatus.POSTPONED:
            self.scheduled_date = datetime.utcnow() + timedelta(days=1)

    def set_technician(self, technician):
        self.technician_id = technician.id
        self.status = TaskStatus.RECEIVED

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'task_type': self.task_type.value,
            'priority': self.priority.value,
            'status': self.status.value,
            'location_name': self.location_name,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'address': self.address,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'scheduled_date': self.scheduled_date.isoformat() if self.scheduled_date else None,
            'completed_date': self.completed_date.isoformat() if self.completed_date else None,
            'creator': self.creator.name if self.creator else None,
            'technician': self.technician.name if self.technician else None,
            'team': self.team.name if self.team else None,
            'report_details': self.report_details,
            'issues_encountered': self.issues_encountered,
            'time_spent': self.time_spent,
            'tools_used': self.tools_used
        }

    def __repr__(self):
        return f'<Task {self.title}>'
