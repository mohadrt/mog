from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db, socketio
from models.user import User
from models.notification import Notification, NotificationStatus, NotificationType
from datetime import datetime

bp = Blueprint('notifications', __name__, url_prefix='/notifications')

# عرض قائمة الإشعارات
@bp.route('/')
@login_required
def list_notifications():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status')

    query = Notification.query.filter_by(recipient_id=current_user.id)

    # فلترة حسب الحالة
    if status:
        query = query.filter_by(status=NotificationStatus(status))

    # ترتيب حسب ت الإنشاء (الأحدث أولاً)
    query = query.order_by(Notification.created_at.desc())

    notifications = query.paginate(
        page=page, per_page=20, error_out=False
    )

    return render_template('notifications/list.html',
                         notifications=notifications,
                         current_status=status)

# عرض تفاصيل الإشعار
@bp.route('/<int:notification_id>')
@login_required
def view_notification(notification_id):
    notification = Notification.query.get_or_404(notification_id)

    # التحقق من أن الإشعار مخصص للمستخدم الحالي
    if notification.recipient_id != current_user.id:
        flash('غير مصرح لك بعرض هذا الإشعار', 'danger')
        return redirect(url_for('notifications.list'))

    # تحديث حالة الإشعار إلى "مقروء"
    if notification.status == NotificationStatus.UNREAD:
        notification.mark_as_read()

    return render_template('notifications/view.html', notification=notification)

# تحديث حالة الإشعار
@bp.route('/<int:notification_id>/update-status', methods=['POST'])
@login_required
def update_notification_status(notification_id):
    notification = Notification.query.get_or_404(notification_id)

    # التحقق من أن الإشعار مخصص للمستخدم الحالي
    if notification.recipient_id != current_user.id:
        return jsonify({'status': 'error', 'message': 'غير مصرح لك بتعديل هذا الإشعار'}), 403

    new_status = request.form.get('status')
    if not new_status or new_status not in [status.value for status in NotificationStatus]:
        return jsonify({'status': 'error', 'message': 'حالة الإشعار غير صالحة'}), 400

    # تحديث حالة الإشعار
    if new_status == NotificationStatus.READ.value:
        notification.mark_as_read()
    elif new_status == NotificationStatus.DISMISSED.value:
        notification.dismiss()

    return jsonify({'status': 'success', 'message': 'تم تحديث حالة الإشعار'})

# حذف الإشعار
@bp.route('/<int:notification_id>/delete', methods=['POST'])
@login_required
def delete_notification(notification_id):
    notification = Notification.query.get_or_404(notification_id)

    # التحقق من أن الإشعار مخصص للمستخدم الحالي
    if notification.recipient_id != current_user.id:
        return jsonify({'status': 'error', 'message': 'غير مصرح لك بحذف هذا الإشعار'}), 403

    db.session.delete(notification)
    db.session.commit()

    return jsonify({'status': 'success', 'message': 'تم حذف الإشعار'})

# إرسال إشعار جديد
@bp.route('/send', methods=['GET', 'POST'])
@login_required
def send_notification():
    if not current_user.is_admin() and not current_user.is_supervisor():
        flash('غير مصرح لك بإرسال إشعارات', 'danger')
        return redirect(url_for('dashboard.dashboard'))

    if request.method == 'POST':
        title = request.form.get('title')
        message = request.form.get('message')
        recipient_id = request.form.get('recipient_id', type=int)
        notification_type = request.form.get('notification_type')
        task_id = request.form.get('task_id', type=int)

        if not all([title, message, notification_type]):
            flash('يرجى ملء جميع الحقول الإلزامية', 'danger')
            return render_template('notifications/send.html')

        # التحقق من وجود المستلم
        if recipient_id:
            recipient = User.query.get(recipient_id)
            if not recipient:
                flash('المستلم غير موجود', 'danger')
                return render_template('notifications/send.html')
        else:
            recipient = None

        # التحقق من وجود المهمة إذا تم تحديدها
        if task_id:
            from models.task import Task
            task = Task.query.get(task_id)
            if not task:
                flash('المهمة غير موجودة', 'danger')
                return render_template('notifications/send.html')
        else:
            task = None

        # إنشاء الإشعار
        notification = Notification(
            title=title,
            message=message,
            notification_type=NotificationType(notification_type),
            recipient_id=recipient.id if recipient else None,
            task_id=task.id if task else None
        )

        db.session.add(notification)
        db.session.commit()

        # إرسال إشعار فوري عبر WebSocket إذا كان موجهاً لمستخدم محدد
        if recipient:
            socketio.emit('new_notification', {
                'notification_id': notification.id,
                'title': notification.title,
                'message': notification.message,
                'notification_type': notification.notification_type.value
            }, room=f'user_{recipient.id}')

        flash('تم إرسال الإشعار بنجاح', 'success')
        return redirect(url_for('notifications.list'))

    return render_template('notifications/send.html')

# اختبار اتصال خادم الإشعارات
@bp.route('/test-connection')
@login_required
def test_connection():
    # إرسال إشعار اختبار
    socketio.emit('connection_test', {'message': 'رسالة اختبار من خادم الإشعارات'}, room=f'user_{current_user.id}')

    return jsonify({'status': 'success', 'message': 'تم إرسال رسالة الاختبار'})
