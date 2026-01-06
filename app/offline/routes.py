from flask import Blueprint

offline_bp = Blueprint('offline', __name__, template_folder='templates')

@offline_bp.route('/')
def offline_home():
    return "Offline Mode OK"
