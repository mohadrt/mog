from flask import Flask, render_template, redirect, url_for, flash, request, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_migrate import Migrate
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, TextAreaField, DateTimeLocalField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import os
import json
import requests
import random
import string
from config import Config

# تهيئة التطبيق
app = Flask(__name__)
app.config.from_object(Config)

# تهيئة قاعدة البيانات
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# تهيئة إدارة الجلسات
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'يرجى تسجيل الدخول للوصول إلى هذه الصفحة.'

# تهيئة SocketIO للإشعارات
socketio = SocketIO(app, cors_allowed_origins="*")

# استيراد النماذج والنماذج والطرق
from models import User, Task, Team, Notification, TechnicianLocation
from routes import auth, dashboard, tasks, technicians, notifications

# تسجيل النطاقات
app.register_blueprint(auth.bp)
app.register_blueprint(dashboard.bp)
app.register_blueprint(tasks.bp)
app.register_blueprint(technicians.bp)
app.register_blueprint(notifications.bp)

# تحميل المستخدم
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# صفحة رئيسية
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.dashboard'))
    return redirect(url_for('auth.login_type'))

# صفحة الاختيار بين أنواع المستخدمين
@app.route('/login-type')
def login_type():
    return render_template('login_type.html')

# تشغيل التطبيق
if __name__ == '__main__':
    with app.app_context():
        db.create_all()

        # التحقق من وجود المستخدمين الافتراضيين
        if not User.query.filter_by(username=Config.DEFAULT_ADMIN['username']).first():
            admin = User(
                username=Config.DEFAULT_ADMIN['username'],
                password=generate_password_hash(Config.DEFAULT_ADMIN['password']),
                name=Config.DEFAULT_ADMIN['name'],
                role=Config.DEFAULT_ADMIN['role']
            )
            db.session.add(admin)

        if not User.query.filter_by(username=Config.DEFAULT_SUPERVISOR['username']).first():
            supervisor = User(
                username=Config.DEFAULT_SUPERVISOR['username'],
                password=generate_password_hash(Config.DEFAULT_SUPERVISOR['password']),
                name=Config.DEFAULT_SUPERVISOR['name'],
                role=Config.DEFAULT_SUPERVISOR['role']
            )
            db.session.add(supervisor)

        for tech_data in Config.DEFAULT_TECHNICIANS:
            if not User.query.filter_by(username=tech_data['username']).first():
                tech = User(
                    username=tech_data['username'],
                    password=generate_password_hash(tech_data['password']),
                    name=tech_data['name'],
                    role=tech_data['role']
                )
                db.session.add(tech)

        db.session.commit()

    # تشغيل التطبيق مع SocketIO
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
