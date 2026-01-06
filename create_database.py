import pymysql
import sys

def create_database():
    """Buat database MySQL secara manual"""
    try:
        # Koneksi ke MySQL server (tanpa database)
        connection = pymysql.connect(
            host='localhost',
            user='root',
            password='',  # Sesuaikan dengan password MySQL Anda
            charset='utf8mb4'
        )
        
        cursor = connection.cursor()
        
        # Buat database jika belum ada
        cursor.execute("CREATE DATABASE IF NOT EXISTS bonus_clothing CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        print("✅ Database 'bonus_clothing' berhasil dibuat")
        
        # Tampilkan semua database
        cursor.execute("SHOW DATABASES")
        databases = cursor.fetchall()
        
        print("\n📊 Databases yang tersedia:")
        for db in databases:
            print(f"   • {db[0]}")
        
        cursor.close()
        connection.close()
        
        return True
        
    except pymysql.err.OperationalError as e:
        print(f"❌ Error koneksi MySQL: {e}")
        print("\n🔧 TROUBLESHOOTING:")
        print("1. Pastikan MySQL service berjalan")
        print("   - XAMPP: Start Apache dan MySQL")
        print("   - WAMP: Klik icon → Put Online")
        print("2. Cek username/password MySQL")
        print("3. Jika ada error 'pymysql not found', install:")
        print("   pip install pymysql cryptography")
        return False

def test_connection():
    """Test koneksi ke database"""
    try:
        connection = pymysql.connect(
            host='localhost',
            user='root',
            password='',
            database='bonus_clothing',
            charset='utf8mb4'
        )
        
        cursor = connection.cursor()
        cursor.execute("SELECT VERSION()")
        version = cursor.fetchone()
        
        print(f"✅ Koneksi berhasil! MySQL Version: {version[0]}")
        
        cursor.close()
        connection.close()
        return True
        
    except pymysql.err.OperationalError as e:
        print(f"❌ Gagal terkoneksi: {e}")
        return False

if __name__ == '__main__':
    print("=" * 60)
    print("🔧 SETUP DATABASE MYSQL - BONUS CLOTHING")
    print("=" * 60)
    
    # Coba install pymysql jika belum ada
    try:
        import pymysql
    except ImportError:
        print("❌ PyMySQL tidak ditemukan. Menginstall...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pymysql", "cryptography"])
        import pymysql
    
    # Buat database
    print("\n1. Membuat database 'bonus_clothing'...")
    create_database()
    
    # Test koneksi
    print("\n2. Testing koneksi ke database...")
    test_connection()
    
    print("\n=" * 60)
    print("📋 LANGKAH SELANJUTNYA:")
    print("1. Edit file run.py jika perlu:")
    print("   app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/bonus_clothing'")
    print("2. Sesuaikan username/password MySQL Anda")
    print("3. Jalankan aplikasi: python run.py")
    print("=" * 60)