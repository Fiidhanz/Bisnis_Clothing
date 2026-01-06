import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt

db = SQLAlchemy()
login_manager = LoginManager()
bcrypt = Bcrypt()

def create_app():
    app = Flask(__name__)
    
    # Konfigurasi
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///bonus_clothing.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Inisialisasi ekstensi
    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    
    # Konfigurasi login
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Silakan login untuk mengakses halaman ini.'
    login_manager.login_message_category = 'warning'
    
    # Register blueprints
    from app.admin.routes import admin_bp
    from app.cashier.routes import cashier_bp
    from app.auth import auth_bp
    
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(cashier_bp, url_prefix='/cashier')
    app.register_blueprint(auth_bp)
    
    # Buat database
    with app.app_context():
        db.create_all()
        
        # Buat admin default jika belum ada
        from app.models import User
        if not User.query.filter_by(username='admin').first():
            admin_user = User(
                username='admin',
                email='admin@bonusclothing.com',
                role='admin'
            )
            admin_user.set_password('admin123')
            db.session.add(admin_user)
            db.session.commit()
    
    return app