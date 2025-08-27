from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from models.user import User
from models.notification import Notification, NotificationType, NotificationStatus

bp = Blueprint('auth', __name__, url_prefix='/auth')

# صفحة اختيار نوع المستخدم
@bp.route('/login-type')
def login_type():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.dashboard'))
    return render_template('login_type.html')

# صفحة تسجيل الدخول
@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.dashboard'))

    user_type = request.args.get('type')
    if not user_type:
        flash('يرجى اختيار نوع المستخدم', 'warning')
        return redirect(url_for('auth.login_type'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = bool(request.form.get('remember', False))

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            if not user.is_active:
                flash('حسابك غير نشط، يرجى التواصل مع المسؤول', 'danger')
                return redirect(url_for('auth.login', type=user_type))

            login_user(user, remember=remember)

            # إنشاء إشعار للدخول الناجح
            notification = Notification(
                title="تسجيل دخول ناجح",
                message=f"تم تسجيل دخولك بنجاح في نظام إدارة مهام الصيانة في {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                notification_type=NotificationType.TASK_UPDATED,
                recipient_id=user.id
            )
            db.session.add(notification)
            db.session.commit()

            # التوجيه حسب نوع المستخدم
            if user.role == 'admin':
                return redirect(url_for('dashboard.dashboard'))
            elif user.role == 'supervisor':
                return redirect(url_for('dashboard.dashboard'))
            elif user.role == 'technician':
                return redirect(url_for('dashboard.technician_dashboard'))
        else:
            flash('اسم المستخدم أو كلمة المرور غير صحيحة', 'danger')

    return render_template('auth/login.html', user_type=user_type)

# تسجيل الخروج
@bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('تم تسجيل الخروج بنجاح', 'success')
    return redirect(url_for('auth.login_type'))

# صفحة تعديل كلمة المرور
@bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        old_password = request.form.get('old_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')

        if not current_user.check_password(old_password):
            flash('كلمة المرور القديمة غير صحيحة', 'danger')
            return render_template('auth/change_password.html')

        if new_password != confirm_password:
            flash('كلمة المرور الجديدة وتأكيدها غير متطابقتين', 'danger')
            return render_template('auth/change_password.html')

        current_user.set_password(new_password)
        db.session.commit()

        flash('تم تغيير كلمة المرور بنجاح', 'success')
        return redirect(url_for('dashboard.dashboard'))

    return render_template('auth/change_password.html')
