from app import db
from datetime import datetime

class TechnicianLocation(db.Model):
    __tablename__ = 'technician_locations'

    id = db.Column(db.Integer, primary_key=True)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    accuracy = db.Column(db.Float)  # دقة الموقع بالمتر
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    # معلومات إضافية
    battery_level = db.Column(db.Float)  # مستوى البطارية (0-100)
    speed = db.Column(db.Float)  # السرعة بالكم/ساعة
    heading = db.Column(db.Float)  # الاتجاه بالدرجات

    # العلاقات
    technician_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'accuracy': self.accuracy,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'technician_id': self.technician_id,
            'technician_name': self.technician.name if self.technician else None,
            'battery_level': self.battery_level,
            'speed': self.speed,
            'heading': self.heading
        }

    def __repr__(self):
        return f'<TechnicianLocation {self.technician.name} at {self.timestamp}>'
