# routes/auth.py
from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, current_user, login_required
from models import db, User

def init_auth_routes(app, login_manager):
    """Initialize authentication routes"""
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    @app.route('/')
    def index():
        return redirect(url_for('login'))
    
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            if current_user.is_admin():
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('cashier_dashboard'))
        
        if request.method == 'POST':
            try:
                username = request.form.get('username', '').strip()
                password = request.form.get('password', '')
                role = request.form.get('role', 'cashier')
                
                if not username or not password:
                    flash('Username dan password wajib diisi!', 'danger')
                    return render_template('auth/login.html')
                
                user = User.query.filter_by(username=username).first()
                
                if user and user.check_password(password):
                    if user.role != role:
                        role_display = 'Administrator' if role == 'admin' else 'Kasir'
                        actual_role = 'Administrator' if user.role == 'admin' else 'Kasir'
                        flash(f'Akun ini adalah {actual_role}, bukan {role_display}. Silakan pilih role yang benar.', 'warning')
                        return render_template('auth/login.html')
                    
                    login_user(user)
                    flash(f'Login berhasil! Selamat datang, {user.username}', 'success')
                    
                    if user.is_admin():
                        return redirect(url_for('admin_dashboard'))
                    else:
                        return redirect(url_for('cashier_dashboard'))
                else:
                    flash('Username atau password salah!', 'danger')
                    
            except Exception as e:
                flash(f'Error: {str(e)}', 'danger')
        
        return render_template('auth/login.html')
    
    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('index'))
        
        if request.method == 'POST':
            try:
                username = request.form.get('username', '').strip()
                email = request.form.get('email', '').strip()
                password = request.form.get('password', '')
                confirm_password = request.form.get('confirm_password', '')
                role = request.form.get('role', 'cashier')
                
                errors = []
                
                if len(username) < 3:
                    errors.append('Username minimal 3 karakter')
                if len(password) < 6:
                    errors.append('Password minimal 6 karakter')
                if password != confirm_password:
                    errors.append('Password tidak cocok')
                
                if not errors:
                    if User.query.filter_by(username=username).first():
                        errors.append('Username sudah digunakan')
                    if User.query.filter_by(email=email).first():
                        errors.append('Email sudah digunakan')
                
                if errors:
                    for error in errors:
                        flash(error, 'danger')
                    return render_template('auth/register.html')
                
                new_user = User(username=username, email=email, role=role)
                new_user.set_password(password)
                
                db.session.add(new_user)
                db.session.commit()
                flash('Registrasi berhasil! Silakan login.', 'success')
                return redirect(url_for('login'))
                
            except Exception as e:
                db.session.rollback()
                flash(f'Error: {str(e)}', 'danger')
        
        return render_template('auth/register.html')
    
    @app.route('/logout')
    @login_required
    def logout():
        logout_user()
        flash('Anda telah logout.', 'info')
        return redirect(url_for('login'))