from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db, socketio
from models.user import User
from models.task import Task, TaskStatus
from models.notification import Notification, NotificationType, NotificationStatus
from datetime import datetime
import json

bp = Blueprint('technicians', __name__, url_prefix='/technicians')

# عرض قائمة الفنيين
@bp.route('/')
@login_required
def list_technicians():
    if not current_user.is_admin() and not current_user.is_supervisor():
        flash('غير مصرح لك بعرض قائمة الفنيين', 'danger')
        return redirect(url_for('dashboard.dashboard'))

    technicians = User.query.filter_by(role='technician').all()
    return render_template('technicians/list.html', technicians=technicians)

# عرض تفاصيل الفني
@bp.route('/<int:technician_id>')
@login_required
def view_technician(technician_id):
    if not current_user.is_admin() and not current_user.is_supervisor():
        flash('غير مصرح لك بعرض تفاصيل الفني', 'danger')
        return redirect(url_for('dashboard.dashboard'))

    technician = User.query.get_or_404(technician_id)
    if not technician.is_technician():
        flash('هذا المستخدم ليس فني', 'danger')
        return redirect(url_for('technicians.list'))

    # المهام الموكلة للفني
    assigned_tasks = Task.query.filter_by(technician_id=technician_id).all()

    # المهام المنجزة
    completed_tasks = Task.query.filter_by(
        technician_id=technician_id,
        status=TaskStatus.COMPLETED
    ).order_by(Task.completed_date.desc()).limit(10).all()

    return render_template('technicians/view.html',
                         technician=technician,
                         assigned_tasks=assigned_tasks,
                         completed_tasks=completed_tasks)

# تعطيل/تفعيل حساب الفني
@bp.route('/<int:technician_id>/toggle-status', methods=['POST'])
@login_required
def toggle_technician_status(technician_id):
    if not current_user.is_admin():
        flash('غير مصرح لك بتعديل حالة هذا الحساب', 'danger')
        return redirect(url_for('dashboard.dashboard'))

    technician = User.query.get_or_404(technician_id)
    if not technician.is_technician():
        flash('هذا المستخدم ليس فني', 'danger')
        return redirect(url_for('technicians.list'))

    technician.is_active = not technician.is_active
    db.session.commit()

    status_text = 'تفعيل' if technician.is_active else 'تعطيل'
    flash(f'تم {status_text} حساب الفني بنجاح', 'success')

    return redirect(url_for('technicians.view', technician_id=technician_id))

# تعديل بيانات الفني
@bp.route('/<int:technician_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_technician(technician_id):
    if not current_user.is_admin():
        flash('غير مصرح لك بتعديل بيانات هذا الفني', 'danger')
        return redirect(url_for('dashboard.dashboard'))

    technician = User.query.get_or_404(technician_id)
    if not technician.is_technician():
        flash('هذا المستخدم ليس فني', 'danger')
        return redirect(url_for('technicians.list'))

    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')

        if not name or not email:
            flash('يرجى ملء جميع الحقول الإلزامية', 'danger')
            return render_template('technicians/edit.html', technician=technician)

        # التحقق من عدم تكرار البريد الإلكتروني
        existing_user = User.query.filter_by(email=email).first()
        if existing_user and existing_user.id != technician_id:
            flash('هذا البريد الإلكتروني مستخدم بالفعل', 'danger')
            return render_template('technicians/edit.html', technician=technician)

        # تحديث بيانات الفني
        technician.name = name
        technician.email = email
        technician.phone = phone

        db.session.commit()

        flash('تم تحديث بيانات الفني بنجاح', 'success')
        return redirect(url_for('technicians.view', technician_id=technician_id))

    return render_template('technicians/edit.html', technician=technician)

# إضافة فني جديد
@bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_technician():
    if not current_user.is_admin():
        flash('غير مصرح لك بإضافة فني جديد', 'danger')
        return redirect(url_for('dashboard.dashboard'))

    if request.method == 'POST':
        username = request.form.get('username')
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if not all([username, name, email, password, confirm_password]):
            flash('يرجى ملء جميع الحقول الإلزامية', 'danger')
            return render_template('technicians/add.html')

        if password != confirm_password:
            flash('كلمة المرور وتأكيدها غير متطابقتين', 'danger')
            return render_template('technicians/add.html')

        # التحقق من عدم تكرار اسم المستخدم والبريد الإلكتروني
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash('اسم المستخدم مستخدم بالفعل', 'danger')
            return render_template('technicians/add.html')

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('هذا البريد الإلكتروني مستخدم بالفعل', 'danger')
            return render_template('technicians/add.html')

        # إنشاء الفني الجديد
        technician = User(
            username=username,
            name=name,
            email=email,
            phone=phone,
            role='technician'
        )
        technician.set_password(password)

        db.session.add(technician)
        db.session.commit()

        flash('تم إضافة الفني بنجاح', 'success')
        return redirect(url_for('technicians.view', technician_id=technician.id))

    return render_template('technicians/add.html')

# تحديث موقع الفني
@bp.route('/update-location', methods=['POST'])
@login_required
def update_location():
    if not current_user.is_technician():
        return jsonify({'status': 'error', 'message': 'غير مصرح لك بتحديث الموقع'}), 403

    latitude = request.form.get('latitude', type=float)
    longitude = request.form.get('longitude', type=float)
    accuracy = request.form.get('accuracy', type=float)
    battery_level = request.form.get('battery_level', type=float)
    speed = request.form.get('speed', type=float)
    heading = request.form.get('heading', type=float)

    if not (latitude and longitude):
        return jsonify({'status': 'error', 'message': 'خطأ في إحداثيات الموقع'}), 400

    # حفظ الموقع في قاعدة البيانات
    from models.technician_location import TechnicianLocation
    location = TechnicianLocation(
        latitude=latitude,
        longitude=longitude,
        accuracy=accuracy,
        technician_id=current_user.id,
        battery_level=battery_level,
        speed=speed,
        heading=heading
    )

    db.session.add(location)
    db.session.commit()

    # إرسال تحديث الموقع إلى جميع العملاء المشتركين
    socketio.emit('technician_location_updated', {
        'technician_id': current_user.id,
        'technician_name': current_user.name,
        'latitude': latitude,
        'longitude': longitude,
        'accuracy': accuracy,
        'battery_level': battery_level,
        'speed': speed,
        'heading': heading,
        'timestamp': location.timestamp.isoformat()
    }, broadcast=True)

    return jsonify({'status': 'success', 'message': 'تم تحديث الموقع بنجاح'})
