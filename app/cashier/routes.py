from flask import Blueprint, render_template
from flask_login import login_required

cashier_bp = Blueprint('cashier', __name__, template_folder='templates/cashier')

@cashier_bp.route('/dashboard')
@login_required
def dashboard():
    return render_template('cashier/activity.html')

@cashier_bp.route('/inventory')
@login_required
def inventory():
    return render_template('cashier/inventory.html')

@cashier_bp.route('/payment')
@login_required
def payment():
    return render_template('cashier/payment.html')

@cashier_bp.route('/products')
@login_required
def products():
    return render_template('cashier/position1.html')