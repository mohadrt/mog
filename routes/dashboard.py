from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db, socketio
from models.user import User
from models.task import Task, TaskStatus, TaskPriority
from models.notification import Notification, NotificationStatus
from datetime import datetime, timedelta
import json

bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

# صفحة لوحة التحكم الرئيسية
@bp.route('/')
@login_required
def dashboard():
    if current_user.is_admin():
        return admin_dashboard()
    elif current_user.is_supervisor():
        return supervisor_dashboard()
    elif current_user.is_technician():
        return technician_dashboard()
    else:
        flash('غير مصرح لك بالدخول إلى هذه الصفحة', 'danger')
        return redirect(url_for('auth.login_type'))

# لوحة تحكم المشرف (سوبر فايزر)
@bp.route('/supervisor')
@login_required
def supervisor_dashboard():
    # الحصول على إحصائيات المهام
    total_tasks = Task.query.count()
    pending_tasks = Task.query.filter_by(status=TaskStatus.RECEIVED).count()
    in_progress_tasks = Task.query.filter_by(status=TaskStatus.IN_PROGRESS).count()
    completed_tasks = Task.query.filter_by(status=TaskStatus.COMPLETED).count()
    postponed_tasks = Task.query.filter_by(status=TaskStatus.POSTPONED).count()

    # المهام حسب الأولوية
    urgent_tasks = Task.query.filter_by(priority=TaskPriority.VERY_URGENT).count()
    important_tasks = Task.query.filter_by(priority=TaskPriority.URGENT).count()
    normal_tasks = Task.query.filter_by(priority=TaskPriority.NORMAL).count()

    # المهام الحديثة
    recent_tasks = Task.query.order_by(Task.created_at.desc()).limit(10).all()

    # المهام المعلقة
    overdue_tasks = Task.query.filter(
        Task.status.in_([TaskStatus.RECEIVED, TaskStatus.IN_PROGRESS]),
        Task.scheduled_date < datetime.now()
    ).count()

    # الإشعارات غير المقروءة
    unread_notifications = Notification.query.filter_by(
        recipient_id=current_user.id,
        status=NotificationStatus.UNREAD
    ).count()

    return render_template('dashboard/supervisor_dashboard.html',
                         total_tasks=total_tasks,
                         pending_tasks=pending_tasks,
                         in_progress_tasks=in_progress_tasks,
                         completed_tasks=completed_tasks,
                         postponed_tasks=postponed_tasks,
                         urgent_tasks=urgent_tasks,
                         important_tasks=important_tasks,
                         normal_tasks=normal_tasks,
                         recent_tasks=recent_tasks,
                         overdue_tasks=overdue_tasks,
                         unread_notifications=unread_notifications)

# لوحة تحكم الفني
@bp.route('/technician')
@login_required
def technician_dashboard():
    # المهام المخصصة للفني
    my_tasks = Task.query.filter_by(technician_id=current_user.id).all()

    # المهام التي قام بها
    completed_tasks = Task.query.filter_by(
        technician_id=current_user.id,
        status=TaskStatus.COMPLETED
    ).order_by(Task.completed_date.desc()).limit(10).all()

    # الإشعارات غير المقروءة
    unread_notifications = Notification.query.filter_by(
        recipient_id=current_user.id,
        status=NotificationStatus.UNREAD
    ).count()

    return render_template('dashboard/technician_dashboard.html',
                         my_tasks=my_tasks,
                         completed_tasks=completed_tasks,
                         unread_notifications=unread_notifications)

# لوحة تحكم المسؤول
@bp.route('/admin')
@login_required
def admin_dashboard():
    # إحصائيات المستخدمين
    total_users = User.query.count()
    admin_users = User.query.filter_by(role='admin').count()
    supervisor_users = User.query.filter_by(role='supervisor').count()
    technician_users = User.query.filter_by(role='technician').count()
    active_users = User.query.filter_by(is_active=True).count()

    # إحصائيات المهام
    total_tasks = Task.query.count()
    pending_tasks = Task.query.filter_by(status=TaskStatus.RECEIVED).count()
    in_progress_tasks = Task.query.filter_by(status=TaskStatus.IN_PROGRESS).count()
    completed_tasks = Task.query.filter_by(status=TaskStatus.COMPLETED).count()
    postponed_tasks = Task.query.filter_by(status=TaskStatus.POSTPONED).count()

    # المستخدمون النشطون مؤخراً
    recent_users = User.query.order_by(User.created_at.desc()).limit(10).all()

    # المهام حسب النوع
    task_types = {}
    for task_type in Task.__dict__.get('__members__', {}):
        if not task_type.startswith('_'):
            task_types[task_type] = Task.query.filter_by(task_type=task_type).count()

    return render_template('dashboard/admin_dashboard.html',
                         total_users=total_users,
                         admin_users=admin_users,
                         supervisor_users=supervisor_users,
                         technician_users=technician_users,
                         active_users=active_users,
                         total_tasks=total_tasks,
                         pending_tasks=pending_tasks,
                         in_progress_tasks=in_progress_tasks,
                         completed_tasks=completed_tasks,
                         postponed_tasks=postponed_tasks,
                         recent_users=recent_users,
                         task_types=task_types)

# تحديث حالة الإشعارات
@bp.route('/mark-notifications-read')
@login_required
def mark_notifications_read():
    notifications = Notification.query.filter_by(
        recipient_id=current_user.id,
        status=NotificationStatus.UNREAD
    ).all()

    for notification in notifications:
        notification.mark_as_read()

    return jsonify({'status': 'success', 'message': 'تم تحديث جميع الإشعارات'})
