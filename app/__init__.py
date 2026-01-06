from flask import Flask
from flask_migrate import Migrate
from .extensions import db
from .admin.routes import admin_bp
from .cashier.routes import cashier_bp
from .shift.routes import shift_bp
from .offline.routes import offline_bp

migrate = Migrate()   # 🔥 TAMBAHKAN INI

def create_app():
    app = Flask(__name__)
    app.config.from_object('config')

    db.init_app(app)
    migrate.init_app(app, db)   # 🔥 INI KUNCI UTAMA

    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(cashier_bp, url_prefix="/cashier")
    app.register_blueprint(shift_bp, url_prefix="/shift")
    app.register_blueprint(offline_bp, url_prefix="/offline")

    return app
