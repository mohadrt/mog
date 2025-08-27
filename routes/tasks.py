from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db, socketio
from models.user import User
from models.task import Task, TaskStatus, TaskPriority, TaskType
from models.team import Team
from models.notification import Notification, NotificationType, NotificationStatus
from datetime import datetime
import json

bp = Blueprint('tasks', __name__, url_prefix='/tasks')

# عرض قائمة المهام
@bp.route('/')
@login_required
def list_tasks():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status')
    priority = request.args.get('priority')
    task_type = request.args.get('task_type')
    technician_id = request.args.get('technician_id', type=int)

    query = Task.query

    # فلترة حسب الحالة
    if status:
        query = query.filter_by(status=TaskStatus(status))

    # فلترة حسب الأولوية
    if priority:
        query = query.filter_by(priority=TaskPriority(priority))

    # فلترة حسب نوع المهمة
    if task_type:
        query = query.filter_by(task_type=TaskType(task_type))

    # فلترة حسب الفني
    if technician_id:
        query = query.filter_by(technician_id=technician_id)

    # ترتيب حسب تاريخ الإنشاء (الأحدث أولاً)
    query = query.order_by(Task.created_at.desc())

    tasks = query.paginate(
        page=page, per_page=20, error_out=False
    )

    # الحصول على قائمة الفنيين
    technicians = User.query.filter_by(role='technician').all()

    return render_template('tasks/list.html',
                         tasks=tasks,
                         technicians=technicians,
                         current_status=status,
                         current_priority=priority,
                         current_task_type=task_type,
                         current_technician=technician_id)

# عرض تفاصيل المهمة
@bp.route('/<int:task_id>')
@login_required
def view_task(task_id):
    task = Task.query.get_or_404(task_id)

    # الحصول على أعضاء الفريق
    team_members = Team.get_team_members(task_id)

    return render_template('tasks/view.html', task=task, team_members=team_members)

# إنشاء مهمة جديدة
@bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_task():
    if not current_user.is_admin() and not current_user.is_supervisor():
        flash('غير مصرح لك بإنشاء مهام جديدة', 'danger')
        return redirect(url_for('tasks.list_tasks'))

    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        task_type = request.form.get('task_type')
        priority = request.form.get('priority')
        location_name = request.form.get('location_name')
        latitude = float(request.form.get('latitude', 0))
        longitude = float(request.form.get('longitude', 0))
        address = request.form.get('address')
        scheduled_date = request.form.get('scheduled_date')

        if not all([title, task_type, priority, location_name]):
            flash('يرجى ملء جميع الحقول الإلزامية', 'danger')
            return render_template('tasks/create.html')

        # إنشاء المهمة
        task = Task(
            title=title,
            description=description,
            task_type=TaskType(task_type),
            priority=TaskPriority(priority),
            location_name=location_name,
            latitude=latitude,
            longitude=longitude,
            address=address,
            creator_id=current_user.id
        )

        # تحديد موعد المهمة إذا تم تحديده
        if scheduled_date:
            task.scheduled_date = datetime.strptime(scheduled_date, '%Y-%m-%dT%H:%M')

        db.session.add(task)
        db.session.commit()

        # إضافة الفريق للمهمة إذا تم تحديد فنيين
        technician1_id = request.form.get('technician1_id', type=int)
        technician2_id = request.form.get('technician2_id', type=int)

        if technician1_id:
            Team.add_member(task.id, technician1_id)
            # إرسال إشعار للفني
            notification = Notification(
                title="تم تعيينك في مهمة جديدة",
                message=f"تم تعيينك في مهمة جديدة: {task.title}",
                notification_type=NotificationType.TASK_ASSIGNED,
                recipient_id=technician1_id,
                task_id=task.id
            )
            db.session.add(notification)

            # إرسال إشعار فوري عبر WebSocket
            socketio.emit('new_task', {
                'task_id': task.id,
                'task_title': task.title,
                'priority': task.priority.value,
                'location': task.location_name
            }, room=f'user_{technician1_id}')

        if technician2_id and technician2_id != technician1_id:
            Team.add_member(task.id, technician2_id)
            # إرسال إشعار للفني
            notification = Notification(
                title="تم تعيينك في مهمة جديدة",
                message=f"تم تعيينك في مهمة جديدة: {task.title}",
                notification_type=NotificationType.TASK_ASSIGNED,
                recipient_id=technician2_id,
                task_id=task.id
            )
            db.session.add(notification)

            # إرسال إشعار فوري عبر WebSocket
            socketio.emit('new_task', {
                'task_id': task.id,
                'task_title': task.title,
                'priority': task.priority.value,
                'location': task.location_name
            }, room=f'user_{technician2_id}')

        db.session.commit()

        flash('تم إنشاء المهمة بنجاح', 'success')
        return redirect(url_for('tasks.view_task', task_id=task.id))

    return render_template('tasks/create.html')

# تحديث المهمة
@bp.route('/<int:task_id>/update', methods=['GET', 'POST'])
@login_required
def update_task(task_id):
    task = Task.query.get_or_404(task_id)

    if not current_user.is_admin() and not current_user.is_supervisor():
        if current_user.is_technician() and task.technician_id != current_user.id:
            flash('غير مصرح لك بتعديل هذه المهمة', 'danger')
            return redirect(url_for('tasks.view_task', task_id=task_id))

    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        task_type = request.form.get('task_type')
        priority = request.form.get('priority')
        location_name = request.form.get('location_name')
        latitude = float(request.form.get('latitude', 0))
        longitude = float(request.form.get('longitude', 0))
        address = request.form.get('address')

        if not all([title, task_type, priority, location_name]):
            flash('يرجى ملء جميع الحقول الإلزامية', 'danger')
            return render_template('tasks/update.html', task=task)

        # تحديث المهمة
        task.title = title
        task.description = description
        task.task_type = TaskType(task_type)
        task.priority = TaskPriority(priority)
        task.location_name = location_name
        task.latitude = latitude
        task.longitude = longitude
        task.address = address

        db.session.commit()

        flash('تم تحديث المهمة بنجاح', 'success')
        return redirect(url_for('tasks.view_task', task_id=task.id))

    return render_template('tasks/update.html', task=task)

# حذف المهمة
@bp.route('/<int:task_id>/delete', methods=['POST'])
@login_required
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)

    if not current_user.is_admin() and not current_user.is_supervisor():
        flash('غير مصرح لك بحذف هذه المهمة', 'danger')
        return redirect(url_for('tasks.view_task', task_id=task_id))

    db.session.delete(task)
    db.session.commit()

    flash('تم حذف المهمة بنجاح', 'success')
    return redirect(url_for('tasks.list_tasks'))

# تغيير حالة المهمة
@bp.route('/<int:task_id>/change-status', methods=['POST'])
@login_required
def change_task_status(task_id):
    task = Task.query.get_or_404(task_id)
    new_status = request.form.get('status')

    if not new_status or new_status not in [status.value for status in TaskStatus]:
        flash('حالة المهمة غير صالحة', 'danger')
        return redirect(url_for('tasks.view_task', task_id=task_id))

    # التحقق من الصلاحيات
    if current_user.is_technician() and task.technician_id != current_user.id:
        flash('غير مصرح لك بتغيير حالة هذه المهمة', 'danger')
        return redirect(url_for('tasks.view_task', task_id=task_id))

    # تحديث حالة المهمة
    task.set_status(TaskStatus(new_status))
    db.session.commit()

    # إرسال إشعار
    notification = Notification(
        title="تم تحديث حالة المهمة",
        message=f"تم تحديث حالة مهمة '{task.title}' إلى: {new_status}",
        notification_type=NotificationType.TASK_UPDATED,
        recipient_id=task.technician_id if task.technician_id else current_user.id,
        task_id=task.id
    )
    db.session.add(notification)
    db.session.commit()

    # إرسال إشعار فوري عبر WebSocket
    socketio.emit('task_status_changed', {
        'task_id': task.id,
        'task_title': task.title,
        'new_status': new_status
    }, room=f'user_{task.technician_id}' if task.technician_id else 'admin')

    flash('تم تحديث حالة المهمة بنجاح', 'success')
    return redirect(url_for('tasks.view_task', task_id=task_id))

# تعيين فني للمهمة
@bp.route('/<int:task_id>/assign-technician', methods=['POST'])
@login_required
def assign_technician(task_id):
    task = Task.query.get_or_404(task_id)
    technician_id = request.form.get('technician_id', type=int)

    if not technician_id:
        flash('يرجى اختيار فني للمهمة', 'danger')
        return redirect(url_for('tasks.view_task', task_id=task_id))

    technician = User.query.get(technician_id)
    if not technician or not technician.is_technician():
        flash 'يرجى اختيار فني صالح للمهمة', 'danger')
        return redirect(url_for('tasks.view_task', task_id=task_id))

    # تعيين الفني للمهمة
    task.set_technician(technician)
    db.session.commit()

    # إضافة الفني للفريق
    Team.add_member(task.id, technician_id)

    # إرسال إشعار
    notification = Notification(
        title="تم تعيينك في مهمة جديدة",
        message=f"تم تعيينك في مهمة جديدة: {task.title}",
        notification_type=NotificationType.TASK_ASSIGNED,
        recipient_id=technician_id,
        task_id=task.id
    )
    db.session.add(notification)
    db.session.commit()

    # إرسال إشعار فوري عبر WebSocket
    socketio.emit('new_task', {
        'task_id': task.id,
        'task_title': task.title,
        'priority': task.priority.value,
        'location': task.location_name
    }, room=f'user_{technician_id}')

    flash('تم تعيين الفني للمهمة بنجاح', 'success')
    return redirect(url_for('tasks.view_task', task_id=task_id))

# تقديم تقرير فني
@bp.route('/<int:task_id>/submit-report', methods=['GET', 'POST'])
@login_required
def submit_report(task_id):
    task = Task.query.get_or_404(task_id)

    if current_user.is_technician() and task.technician_id != current_user.id:
        flash('غير مصرح لك بتقديم تقرير لهذه المهمة', 'danger')
        return redirect(url_for('tasks.view_task', task_id=task_id))

    if request.method == 'POST':
        report_details = request.form.get('report_details')
        issues_encountered = request.form.get('issues_encountered')
        time_spent = request.form.get('time_spent')
        tools_used = request.form.get('tools_used')

        if not report_details:
            flash('يرجى إدخال تفاصيل التقرير', 'danger')
            return render_template('tasks/submit_report.html', task=task)

        # تحديث التقرير
        task.report_details = report_details
        task.issues_encountered = issues_encountered
        task.time_spent = time_spent
        task.tools_used = tools_used

        # تغيير حالة المهمة إلى مُنجزة
        task.set_status(TaskStatus.COMPLETED)

        db.session.commit()

        # إرسال إشعار
        notification = Notification(
            title="تم إنجاز المهمة",
            message=f"تم إنجاز المهمة '{task.title}' بواسطة {current_user.name}",
            notification_type=NotificationType.TASK_COMPLETED,
            recipient_id=task.creator_id,
            task_id=task.id
        )
        db.session.add(notification)
        db.session.commit()

        # إرسال إشعار فوري عبر WebSocket
        socketio.emit('task_completed', {
            'task_id': task.id,
            'task_title': task.title,
            'completed_by': current_user.name
        }, room=f'user_{task.creator_id}')

        flash('تم تقديم التقرير بنجاح', 'success')
        return redirect(url_for('tasks.view_task', task_id=task_id))

    return render_template('tasks/submit_report.html', task=task)

# عرض الخريطة
@bp.route('/map')
@login_required
def map():
    return render_template('tasks/map.html')
