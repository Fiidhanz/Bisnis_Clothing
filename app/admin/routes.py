from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user

admin_bp = Blueprint('admin', __name__, template_folder='templates/admin')

@admin_bp.before_request
@login_required
def require_admin():
    if not current_user.is_admin():
        flash('Akses ditolak! Hanya admin yang dapat mengakses halaman ini.', 'danger')
        return redirect(url_for('cashier.dashboard'))

@admin_bp.route('/dashboard')
def dashboard():
    return render_template('admin/dashboard.html', user=current_user)

@admin_bp.route('/categories')
def categories():
    return render_template('admin/categories.html')

@admin_bp.route('/items')
def items():
    return render_template('admin/items.html')

@admin_bp.route('/purchase')
def purchase():
    return render_template('admin/purchase.html')

@admin_bp.route('/report')
def report():
    return render_template('admin/report.html')

@admin_bp.route('/summary')
def summary():
    return render_template('admin/summary.html')