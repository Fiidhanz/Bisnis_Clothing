from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models import User
from app.auth import auth_bp

@auth_bp.route('/')
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect_to_dashboard()
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = True if request.form.get('remember') else False
        
        user = User.query.filter_by(username=username, is_active=True).first()
        
        if user and user.check_password(password):
            login_user(user, remember=remember)
            flash(f'Login berhasil! Selamat datang, {user.username}', 'success')
            return redirect_to_dashboard()
        else:
            flash('Username atau password salah!', 'danger')
    
    return render_template('auth/login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect_to_dashboard()
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        role = request.form.get('role', 'cashier')
        
        # Validasi
        errors = []
        
        if len(username) < 3:
            errors.append('Username minimal 3 karakter')
        
        if password != confirm_password:
            errors.append('Password tidak cocok')
        
        if len(password) < 6:
            errors.append('Password minimal 6 karakter')
        
        if User.query.filter_by(username=username).first():
            errors.append('Username sudah digunakan')
        
        if User.query.filter_by(email=email).first():
            errors.append('Email sudah digunakan')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
        else:
            # Buat user baru
            new_user = User(
                username=username,
                email=email,
                role=role
            )
            new_user.set_password(password)
            
            db.session.add(new_user)
            db.session.commit()
            
            flash('Registrasi berhasil! Silakan login.', 'success')
            return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Anda telah logout.', 'info')
    return redirect(url_for('auth.login'))

def redirect_to_dashboard():
    """Redirect ke dashboard berdasarkan role"""
    if current_user.is_admin():
        return redirect(url_for('admin.dashboard'))
    else:
        return redirect(url_for('cashier.dashboard'))