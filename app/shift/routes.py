from flask import Blueprint, render_template

shift_bp = Blueprint('shift', __name__, template_folder='templates')

@shift_bp.route('/')
def shift_home():
    return "Shift Kasir OK"
