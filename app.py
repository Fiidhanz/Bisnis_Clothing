# app.py
from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate
from sqlalchemy import text
import pymysql
import os
import json
from datetime import datetime
import pytz

# ========== VARIABEL GLOBAL ==========
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_FOLDER = os.path.join(BASE_DIR, 'templates')
STATIC_FOLDER = os.path.join(BASE_DIR, 'static')

# ========== BUAT OBJEK APP TERLEBIH DAHULU ==========
app = Flask(__name__, 
            template_folder=TEMPLATE_FOLDER,
            static_folder=STATIC_FOLDER)

# Import models dan routes SETELAH app dibuat
try:
    from models import db, init_database
    from routes.auth import init_auth_routes
    from routes.admin import init_admin_routes
    from routes.cashier import init_cashier_routes
    print("✅ Semua modul berhasil diimport")
except ImportError as e:
    print(f"❌ Error import: {e}")
    print("\n💡 SOLUSI:")
    print("1. Pastikan semua file ada:")
    print("   - app.py (ini)")
    print("   - models.py")
    print("   - routes/__init__.py")
    print("   - routes/auth.py")
    print("   - routes/admin.py")
    print("   - routes/cashier.py")
    print("2. Jalankan dari folder 'Bisnis Clothing': python app.py")
    print("3. Pastikan struktur folder benar:")
    print("   Bisnis Clothing/")
    print("   ├── app.py")
    print("   ├── models.py")
    print("   ├── routes/")
    print("   │   ├── __init__.py")
    print("   │   ├── auth.py")
    print("   │   ├── admin.py")
    print("   │   └── cashier.py")
    print("   ├── templates/")
    print("   └── static/")
    import sys
    sys.exit(1)

print("=" * 60)
print("🚀 MENGINISIALISASI APLIKASI BISNIS CLOTHING (WIB TIMEZONE)")
print("=" * 60)
print(f"📂 Base directory: {BASE_DIR}")
print(f"📁 Template folder: {TEMPLATE_FOLDER}")
print(f"📁 Static folder: {STATIC_FOLDER}")

if not os.path.exists(TEMPLATE_FOLDER):
    print(f"⚠️  Membuat folder templates...")
    os.makedirs(TEMPLATE_FOLDER, exist_ok=True)

# ========== KONFIGURASI APLIKASI ==========
app.config['SECRET_KEY'] = 'bisnis-clothing-secret-key-2025-change-in-production'

# ========== KONFIGURASI UPLOAD ==========
# Definisikan UPLOAD_FOLDER SETELAH app dibuat
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max file size
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# Pastikan folder uploads ada
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'products'), exist_ok=True)

print(f"📁 Upload folder: {app.config['UPLOAD_FOLDER']}")

# ... sisanya tetap sama ...

# ========== TEMPLATE FILTERS ==========
@app.template_filter('format_wib_datetime')
def format_wib_datetime_filter(value, format_str='%d/%m/%Y %H:%M'):
    """Format datetime to WIB timezone"""
    if not value:
        return ''
    
    wib_tz = pytz.timezone('Asia/Jakarta')
    
    try:
        # If value is string, parse it
        if isinstance(value, str):
            if 'T' in value:
                dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
            else:
                dt = datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
        else:
            dt = value
        
        # Convert to WIB
        if dt.tzinfo is None:
            # Assume it's UTC
            dt = pytz.utc.localize(dt)
        
        dt_wib = dt.astimezone(wib_tz)
        return dt_wib.strftime(format_str)
    except Exception as e:
        app.logger.error(f"Error formatting datetime: {e}")
        return str(value)

@app.template_filter('format_wib_date')
def format_wib_date_filter(value):
    """Format date only in WIB"""
    return format_wib_datetime_filter(value, '%d/%m/%Y')

@app.template_filter('format_wib_time')
def format_wib_time_filter(value):
    """Format time only in WIB"""
    return format_wib_datetime_filter(value, '%H:%M:%S')

@app.template_filter('format_wib_datetime_long')
def format_wib_datetime_long_filter(value):
    """Format datetime with full format in WIB"""
    return format_wib_datetime_filter(value, '%d %B %Y %H:%M:%S')

# ========== KONFIGURASI DATABASE ==========
MYSQL_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'port': 3306
}

DATABASE_NAME = 'bisnis_clothing'

# ========== FUNGSI UNTUK WIB TIMEZONE ==========
def get_wib_timezone():
    """Return WIB timezone (Asia/Jakarta)"""
    return pytz.timezone('Asia/Jakarta')

def get_current_wib_time():
    """Get current time in WIB"""
    wib_tz = get_wib_timezone()
    return datetime.now(wib_tz)

def convert_to_wib(utc_time):
    """Convert UTC time to WIB"""
    if utc_time is None:
        return None
    wib_tz = get_wib_timezone()
    if utc_time.tzinfo is None:
        # Assume UTC if no timezone
        utc_time = pytz.utc.localize(utc_time)
    return utc_time.astimezone(wib_tz)

def format_wib_datetime(dt, format_str='%d/%m/%Y %H:%M:%S'):
    """Format datetime in WIB"""
    if dt is None:
        return ''
    wib_dt = convert_to_wib(dt) if dt.tzinfo else dt
    return wib_dt.strftime(format_str)

# ========== TEMPLATE FILTERS ==========
@app.template_filter('format_currency')
def format_currency(value):
    """Format number as Indonesian Rupiah"""
    try:
        return f"Rp {int(value):,}".replace(',', '.')
    except (ValueError, TypeError):
        return f"Rp 0"

@app.template_filter('format_number')
def format_number(value):
    """Format number with thousand separators"""
    try:
        return "{:,.0f}".format(float(value)).replace(",", ".")
    except:
        return "0"

@app.template_filter('format_wib_date_only')
def format_wib_date_only(value):
    """Format date only (no time)"""
    try:
        if isinstance(value, str):
            dt = datetime.strptime(value.split()[0], '%Y-%m-%d')
        else:
            dt = value
        
        wib_tz = get_wib_timezone()
        if dt.tzinfo is None:
            dt = wib_tz.localize(dt)
        
        return dt.strftime('%d/%m/%Y')
    except:
        return str(value)

@app.template_filter('time_ago')
def time_ago_filter(value):
    """Show time ago in Indonesian"""
    try:
        if isinstance(value, str):
            if 'T' in value:
                dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
            else:
                dt = datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
        else:
            dt = value
        
        now_wib = get_current_wib_time()
        if dt.tzinfo is None:
            # Assume the time is in WIB
            dt = get_wib_timezone().localize(dt)
        else:
            dt = convert_to_wib(dt)
        
        diff = now_wib - dt
        
        if diff.days > 365:
            years = diff.days // 365
            return f"{years} tahun yang lalu"
        elif diff.days > 30:
            months = diff.days // 30
            return f"{months} bulan yang lalu"
        elif diff.days > 0:
            return f"{diff.days} hari yang lalu"
        elif diff.seconds > 3600:
            hours = diff.seconds // 3600
            return f"{hours} jam yang lalu"
        elif diff.seconds > 60:
            minutes = diff.seconds // 60
            return f"{minutes} menit yang lalu"
        else:
            return "Baru saja"
    except Exception as e:
        app.logger.error(f"Error in time_ago filter: {e}")
        return "Tidak diketahui"

# ========== CONTEXT PROCESSOR ==========
@app.context_processor
def inject_timezone():
    """Inject timezone functions into all templates"""
    return {
        'current_wib_time': get_current_wib_time(),
        'wib_timezone': get_wib_timezone(),
        'format_wib_datetime': format_wib_datetime,
        'get_wib_timezone': get_wib_timezone
    }

# ========== CREATE DATABASE ==========
def create_database_if_not_exists():
    """Buat database jika belum ada"""
    try:
        connection = pymysql.connect(
            host=MYSQL_CONFIG['host'],
            user=MYSQL_CONFIG['user'],
            password=MYSQL_CONFIG['password'],
            port=MYSQL_CONFIG['port'],
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        
        with connection.cursor() as cursor:
            cursor.execute(f"SHOW DATABASES LIKE '{DATABASE_NAME}'")
            result = cursor.fetchone()
            
            if not result:
                print(f"📦 Membuat database '{DATABASE_NAME}'...")
                cursor.execute(f"CREATE DATABASE {DATABASE_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
                print(f"✅ Database '{DATABASE_NAME}' berhasil dibuat")
            else:
                print(f"✅ Database '{DATABASE_NAME}' sudah ada")
        
        connection.close()
        return True
        
    except pymysql.err.OperationalError as e:
        print(f"❌ Gagal koneksi ke MySQL: {e}")
        print("   Pastikan MySQL service sedang berjalan!")
        return False
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

if not create_database_if_not_exists():
    print("⚠️  Database tidak bisa dibuat, aplikasi mungkin tidak berfungsi dengan baik")

# ========== DATABASE CONFIGURATION WITH WIB TIMEZONE ==========
# Konfigurasi database dengan timezone WIB
app.config['SQLALCHEMY_DATABASE_URI'] = f"mysql+pymysql://{MYSQL_CONFIG['user']}:{MYSQL_CONFIG['password']}@{MYSQL_CONFIG['host']}:{MYSQL_CONFIG['port']}/{DATABASE_NAME}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_recycle': 280,
    'pool_pre_ping': True,
    'connect_args': {
        'init_command': "SET time_zone = '+07:00'",  # SET WIB TIMEZONE
        'charset': 'utf8mb4'
    }
}

# Inisialisasi ekstensi dengan app
db.init_app(app)
migrate = Migrate(app, db)

# Inisialisasi Login Manager
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Silakan login untuk mengakses halaman ini.'
login_manager.login_message_category = 'warning'

# ========== INISIALISASI ROUTES ==========
print("\n📋 MEMPERSIAPKAN ROUTES...")

init_auth_routes(app, login_manager)
init_admin_routes(app)
init_cashier_routes(app)

print("✅ Routes berhasil diinisialisasi")

# ========== INISIALISASI DATABASE ==========
print("\n🗄️  INISIALISASI DATABASE (WIB TIMEZONE)...")
with app.app_context():
    try:
        # Set timezone untuk session ini
        db.session.execute(text("SET time_zone = '+07:00'"))
        
        db.create_all()
        
        # ⭐ TAMBAHKAN INI: Cleanup shift duplikat
        print("🧹 Membersihkan shift duplikat...")
        from models import cleanup_duplicate_shifts
        cleanup_duplicate_shifts()

        init_database()
        
        # Verifikasi timezone
        result = db.session.execute("SELECT @@global.time_zone, @@session.time_zone").fetchone()
        print(f"⏰ Timezone Database: Global={result[0]}, Session={result[1]}")
        
        print("✅ Database berhasil diinisialisasi (WIB)")
    except Exception as e:
        print(f"⚠️  Error inisialisasi database: {str(e)}")
        import traceback
        traceback.print_exc()

print("\n" + "=" * 60)
print("✅ APLIKASI SIAP DIPAKAI (WIB TIMEZONE)")
print("=" * 60)
print(f"🕐 Waktu Sekarang (WIB): {get_current_wib_time().strftime('%d/%m/%Y %H:%M:%S')}")
print("\n👥 USER DEFAULT:")
print("   • Admin:  username='admin', password='admin123'")
print("   • Kasir: username='kasir', password='kasir123'")
print("\n🌐 ROUTE UTAMA:")
print("   • Login:                http://localhost:5000/login")
print("   • Admin Dashboard:      http://localhost:5000/admin/dashboard")
print("   • Cashier Dashboard:    http://localhost:5000/cashier/dashboard")
print("=" * 60)

# ========== RUN SERVER ==========
if __name__ == '__main__':
    print("\n🚀 STARTING BISNIS CLOTHING SERVER (WIB)...")
    print(f"⏳ Waktu mulai: {get_current_wib_time().strftime('%d/%m/%Y %H:%M:%S')}")
    print("Mohon tunggu...\n")
    
    try:
        app.run(debug=True, host='0.0.0.0', port=5000)
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        input("\nTekan Enter untuk keluar...")