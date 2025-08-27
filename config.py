import os
from dotenv import load_dotenv

# تحميل المتغيرات البيئية من ملف .env
load_dotenv()

# إعدادات التطبيق
class Config:
    # إعدادات قاعدة البيانات
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///maintenance.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # إعدادات الجلسة
    SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-here')
    PERMANENT_SESSION_LIFETIME = 3600  # ساعة واحدة

    # إعدادات Google Maps API
    GOOGLE_MAPS_API_KEY = os.getenv('GOOGLE_MAPS_API_KEY', 'your-google-maps-api-key')

    # إعدانات الإشعارات
    NOTIFICATION_SERVER = os.getenv('NOTIFICATION_SERVER', 'http://localhost:5001')
    NOTIFICATION_RECONNECT_DELAY = 5  # ثواني

    # إعدادات التحميل
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB

    # إعدادات البريد الإلكتروني
    MAIL_SERVER = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.getenv('MAIL_PORT', '587'))
    MAIL_USE_TLS = os.getenv('MAIL_USE_TLS', 'true').lower() in ['true', 'on', '1']
    MAIL_USERNAME = os.getenv('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.getenv('MAIL_PASSWORD', '')

    # إعدادات المستخدمين الافتراضيين
    DEFAULT_ADMIN = {
        'username': 'admin',
        'password': 'admin123',
        'name': 'مدير النظام',
        'role': 'admin'
    }

    DEFAULT_SUPERVISOR = {
        'username': 'its_mohummed',
        'password': '4430421',
        'name': 'سوبر فايزر',
        'role': 'supervisor'
    }

    DEFAULT_TECHNICIANS = [
        {
            'username': 'tech1',
            'password': 'tech123',
            'name': 'فني 1',
            'role': 'technician'
        },
        {
            'username': 'tech2',
            'password': 'tech123',
            'name': 'فني 2',
            'role': 'technician'
        }
    ]
