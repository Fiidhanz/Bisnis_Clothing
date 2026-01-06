# models.py
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from flask_bcrypt import Bcrypt
from datetime import datetime
from sqlalchemy import event

# Inisialisasi ekstensi
db = SQLAlchemy()
bcrypt = Bcrypt()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='cashier')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
    
    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role == 'admin'
    
    def is_cashier(self):
        return self.role == 'cashier'
    
    def __repr__(self):
        return f'<User {self.username} - {self.role}>'

class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f'<Category {self.name}>'

class Product(db.Model):
    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    
    # Category
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    category = db.relationship('Category', backref=db.backref('products', lazy=True))
    
    # Harga default
    price = db.Column(db.Float, nullable=False, default=0)
    
    # Field baru yang sudah ditambahkan
    brand = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(20), default='active')
    tax_rate = db.Column(db.Float, default=0.0)
    requires_prescription = db.Column(db.Boolean, default=False)
    has_expiry_date = db.Column(db.Boolean, default=False)
    track_inventory = db.Column(db.Boolean, default=True)
    stock = db.Column(db.Integer, nullable=False, default=0)
    low_stock_alert = db.Column(db.Integer, default=10)
    track_cogs = db.Column(db.Boolean, default=False)
    image = db.Column(db.String(255), nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    variants = db.relationship('ProductVariant', backref='product', cascade='all, delete-orphan', lazy=True)
    
    @property
    def is_low_stock(self):
        """Check if main product stock is low"""
        if self.main_stock is None:
            return False
        return self.main_stock <= self.low_stock_alert
    
    @property
    def display_stock(self):
        """Untuk backward compatibility"""
        return self.main_stock or 0
    
    @property
    def available_stock(self):
        """Total stok yang tersedia (main stock + variant stocks)"""
        total = self.main_stock or 0
        for variant in self.variants:
            if variant.stock:
                total += variant.stock
        return total
    
    def __repr__(self):
        return f'<Product {self.name}>'

class ProductVariant(db.Model):
    __tablename__ = 'product_variants'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False, default='Default')
    price = db.Column(db.Float, nullable=False, default=0)
    sku = db.Column(db.String(50), unique=True, nullable=True)
    barcode = db.Column(db.String(100), nullable=True)
    weight = db.Column(db.Integer, nullable=True)
    dimensions = db.Column(db.String(50), nullable=True)
    stock = db.Column(db.Integer, nullable=False, default=0)
    alert_at = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def is_low_stock(self):
        """Check if variant stock is low"""
        if self.stock is None or self.alert_at is None:
            return False
        return self.stock <= self.alert_at
    
    def __repr__(self):
        return f'<ProductVariant {self.name} of Product {self.product_id}>'

class StockLog(db.Model):
    __tablename__ = 'stock_logs'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    variant_id = db.Column(db.Integer, db.ForeignKey('product_variants.id'), nullable=True)
    product_name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # add, reduce, set
    amount = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(50), nullable=False)
    previous_stock = db.Column(db.Integer, nullable=False)
    new_stock = db.Column(db.Integer, nullable=False)
    note = db.Column(db.Text, nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    product = db.relationship('Product', backref='stock_logs')
    variant = db.relationship('ProductVariant', backref='stock_logs')
    user = db.relationship('User', backref='stock_logs')
    
    def __repr__(self):
        return f'<StockLog {self.product_name} - {self.type} {self.amount}>'

class Transaction(db.Model):
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    transaction_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    cashier_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    subtotal = db.Column(db.Float, nullable=False)
    discount = db.Column(db.Float, default=0, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    amount_paid = db.Column(db.Float, nullable=False)
    change_amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(20), nullable=False, default='cash')
    status = db.Column(db.String(20), nullable=False, default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    cashier = db.relationship('User', backref='transactions')
    items = db.relationship('TransactionItem', backref='transaction', lazy=True, cascade='all, delete-orphan')

# models.py - Perbaiki model TransactionItem

class TransactionItem(db.Model):
    __tablename__ = 'transaction_items'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transactions.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    
    # TAMBAHKAN INI - kolom variant_id harus nullable
    variant_id = db.Column(db.Integer, db.ForeignKey('product_variants.id'), nullable=True)
    
    product_name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)
    subtotal = db.Column(db.Float, nullable=False)
    
    # Relationships
    product = db.relationship('Product', backref='transaction_items')
    variant = db.relationship('ProductVariant', backref='transaction_items')
    
    def __repr__(self):
        return f'<TransactionItem {self.product_name} x {self.quantity}>'

class Supplier(db.Model):
    __tablename__ = 'suppliers'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(50))
    email = db.Column(db.String(150))
    address = db.Column(db.Text)
    status = db.Column(db.String(20), default='Active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Supplier {self.name}>'

class PurchaseOrder(db.Model):
    __tablename__ = 'purchase_orders'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    po_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    outlet = db.Column(db.String(100), nullable=False)
    supplier = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(20), default='pending', nullable=False)
    total_amount = db.Column(db.Float, default=0.0, nullable=False)
    note = db.Column(db.Text, nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    expected_delivery = db.Column(db.Date, nullable=True)
    fulfilled_at = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    creator = db.relationship('User', backref='purchase_orders')
    items = db.relationship('PurchaseOrderItem', backref='purchase_order', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<PurchaseOrder {self.po_number} - {self.status}>'
    
    # ====== PERBAIKAN METHOD approve() ======
    def approve(self, user_id):
        """Approve purchase order and update stock - FIXED untuk variant yang dipilih"""
        if self.status != 'pending':
            return False, f"Order is already {self.status}"
        
        try:
            # Debug info
            print(f"🔍 Approving PO: {self.po_number}")
            print(f"📦 Total items: {len(self.items)}")
            
            # Update each item's stock
            for item in self.items:
                product = Product.query.get(item.product_id)
                if product:
                    print(f"  📝 Processing item: {product.name}, Qty: {item.quantity}, Variant ID: {item.variant_id}")
                    
                    # CEK APAKAH ADA VARIANT_ID YANG DIPILIH
                    if item.variant_id:
                        # 1. UPDATE VARIANT YANG DIPILIH (M, L, XL, dll)
                        variant = ProductVariant.query.get(item.variant_id)
                        if variant:
                            # Pastikan variant belong ke product yang benar
                            if variant.product_id != product.id:
                                return False, f"Variant {variant.name} doesn't belong to product {product.name}"
                            
                            # Update stock variant yang DIPILIH
                            previous_variant_stock = variant.stock if variant.stock is not None else 0
                            variant.stock = (variant.stock or 0) + item.quantity
                            
                            # Create stock log untuk variant YANG DIPILIH
                            variant_stock_log = StockLog(
                                product_id=product.id,
                                variant_id=variant.id,
                                product_name=f"{product.name} - {variant.name}",
                                type='add',
                                amount=item.quantity,
                                reason='purchase_order_approval',
                                previous_stock=previous_variant_stock,
                                new_stock=variant.stock,
                                created_by=user_id,
                                note=f"PO: {self.po_number} (Variant: {variant.name})"
                            )
                            db.session.add(variant_stock_log)
                            
                            print(f"    ✅ Variant '{variant.name}' stock: {previous_variant_stock} → {variant.stock}")
                        else:
                            print(f"    ⚠️ Variant {item.variant_id} not found, updating main product instead")
                            # Fallback ke main product jika variant tidak ditemukan
                            self._update_main_product_stock(product, item, user_id)
                    
                    else:
                        # 2. UPDATE MAIN PRODUCT (tidak ada variant yang dipilih)
                        self._update_main_product_stock(product, item, user_id)
            
            # Update PO status
            self.status = 'approved'
            self.fulfilled_at = datetime.utcnow()
            
            db.session.commit()
            print(f"✅ PO {self.po_number} approved successfully")
            return True, "Purchase order approved and stock updated successfully"
            
        except Exception as e:
            db.session.rollback()
            import traceback
            traceback.print_exc()
            return False, f"Error approving order: {str(e)}"
    
    def _update_main_product_stock(self, product, item, user_id):
        """Helper method untuk update main product stock"""
        if product.stock is None:
            product.stock = 0
        
        # Simpan stock sebelumnya untuk log
        previous_stock = product.stock
        product.stock += item.quantity
        
        # Create stock log untuk main product
        stock_log = StockLog(
            product_id=product.id,
            product_name=f"{product.name} (Main)",
            type='add',
            amount=item.quantity,
            reason='purchase_order_approval',
            previous_stock=previous_stock,
            new_stock=product.stock,
            created_by=user_id,
            note=f"PO: {self.po_number}"
        )
        db.session.add(stock_log)
        
        print(f"    ✅ Main product '{product.name}' stock: {previous_stock} → {product.stock}")
    
    def mark_as_fulfilled(self, user_id):
        """Mark purchase order as fulfilled"""
        if self.status != 'approved':
            return False, f"Order must be approved before fulfillment. Current status: {self.status}"
        
        try:
            self.status = 'fulfilled'
            self.fulfilled_at = datetime.utcnow()
            db.session.commit()
            return True, "Purchase order marked as fulfilled"
        except Exception as e:
            db.session.rollback()
            return False, f"Error updating order: {str(e)}"
    
    def cancel(self, user_id):
        """Cancel purchase order"""
        if self.status not in ['pending', 'approved']:
            return False, f"Cannot cancel order with status: {self.status}"
        
        try:
            self.status = 'cancelled'
            db.session.commit()
            return True, "Purchase order cancelled"
        except Exception as e:
            db.session.rollback()
            return False, f"Error cancelling order: {str(e)}"
    # ====== AKHIR METHOD BARU ======
    
    

# models.py - Pastikan PurchaseOrderItem punya variant_id

class PurchaseOrderItem(db.Model):
    __tablename__ = 'purchase_order_items'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    purchase_order_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id', ondelete='CASCADE'), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, index=True)
    
    # TAMBAHKAN VARIANT_ID
    variant_id = db.Column(db.Integer, db.ForeignKey('product_variants.id'), nullable=True)  # Bisa null untuk main product
    
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    received_quantity = db.Column(db.Integer, default=0, nullable=False)
    
    # Relationships
    product = db.relationship('Product', backref='purchase_items')
    variant = db.relationship('ProductVariant', backref='purchase_items')  # Tambahkan relationship
    
    def __repr__(self):
        return f'<PurchaseOrderItem {self.product_id} x {self.quantity}>'


# ========== PERBAIKAN MODEL UNTUK STOCK REPORT ==========

class StockMovement(db.Model):
    __tablename__ = 'stock_movements'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    variant_id = db.Column(db.Integer, db.ForeignKey('product_variants.id'), nullable=True)
    movement_type = db.Column(db.String(20), nullable=False)  # 'purchase', 'sale', 'adjustment'
    quantity = db.Column(db.Integer, nullable=False)
    reference_id = db.Column(db.Integer)  # ID dari PurchaseOrder, Transaction, atau StockLog
    reference_type = db.Column(db.String(50))  # 'purchase_order', 'transaction', 'stock_adjustment'
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    product = db.relationship('Product', backref='stock_movements')
    variant = db.relationship('ProductVariant', backref='stock_movements')


# models.py - Perbaikan relationship

class CashDrawer(db.Model):
    __tablename__ = 'cash_drawers'
    
    id = db.Column(db.Integer, primary_key=True)
    drawer_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    cashier_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    opening_balance = db.Column(db.Float, nullable=False, default=0)
    closing_balance = db.Column(db.Float, nullable=True)
    expected_cash = db.Column(db.Float, nullable=True)
    actual_cash = db.Column(db.Float, nullable=True)
    cash_in = db.Column(db.Float, default=0, nullable=False)
    cash_out = db.Column(db.Float, default=0, nullable=False)
    difference = db.Column(db.Float, nullable=True)
    status = db.Column(db.String(20), default='closed', nullable=False, index=True)
    notes = db.Column(db.Text, nullable=True)
    opened_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    closed_at = db.Column(db.DateTime, nullable=True)
    reconciled_at = db.Column(db.DateTime, nullable=True)
    duration_minutes = db.Column(db.Integer, default=0, nullable=False)
    
    # Relationships - PERBAIKAN: Hapus backref ke logs karena sudah ada di CashDrawerLog
    cashier = db.relationship('User', backref='cash_drawers')
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.drawer_number:
            self.drawer_number = self.generate_drawer_number()
    
    def generate_drawer_number(self):
        timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
        return f"SHIFT-{self.cashier_id}-{timestamp}"
    
    @property
    def is_active(self):
        return self.status == 'open'
    
    def calculate_duration(self):
        if not self.opened_at:
            return 0
        
        if self.status == 'open':
            end_time = datetime.utcnow()
        elif self.closed_at:
            end_time = self.closed_at
        else:
            return 0
        
        duration = end_time - self.opened_at
        return int(duration.total_seconds() // 60)
    
    def update_duration(self):
        self.duration_minutes = self.calculate_duration()
    
    def __repr__(self):
        return f'<CashDrawer {self.drawer_number} - {self.status}>'


class CashDrawerLog(db.Model):
    __tablename__ = 'cash_drawer_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    cash_drawer_id = db.Column(db.Integer, db.ForeignKey('cash_drawers.id'), nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(255), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships - PERBAIKAN: Gunakan nama yang berbeda
    cash_drawer = db.relationship('CashDrawer', backref='drawer_logs')  # Ganti dari 'logs' ke 'drawer_logs'
    user = db.relationship('User', backref='drawer_logs')
    
    def __repr__(self):
        return f'<CashDrawerLog {self.transaction_type} - Rp {self.amount}>'


class CashDenomination(db.Model):
    __tablename__ = 'cash_denominations'
    
    id = db.Column(db.Integer, primary_key=True)
    cash_drawer_id = db.Column(db.Integer, db.ForeignKey('cash_drawers.id'), nullable=False)
    denomination = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    total = db.Column(db.Float, nullable=False)
    
    # Relationships
    cash_drawer = db.relationship('CashDrawer', backref='denominations')
    
    def __repr__(self):
        return f'<CashDenomination Rp {self.denomination:,} x {self.quantity}>'




def init_database():
    """Inisialisasi database dan buat tabel"""
    print("\n🗄️  INISIALISASI DATABASE...")
    
    try:
        db.create_all()
        print("✅ Semua tabel berhasil dibuat")
        
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', email='admin@bisnisclothing.com', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            print("✅ User admin dibuat")
        
        if not User.query.filter_by(username='kasir').first():
            kasir = User(username='kasir', email='kasir@bisnisclothing.com', role='cashier')
            kasir.set_password('kasir123')
            db.session.add(kasir)
            print("✅ User kasir dibuat")
        
        if Category.query.count() == 0:
            categories = [
                Category(name='Jaket', description='Jaket dan Outerwear'),
                Category(name='T-Shirt', description='Kaos dan T-Shirt'),
                Category(name='Jeans', description='Celana Jeans'),
                Category(name='Dress', description='Gaun dan Dress'),
                Category(name='Accessories', description='Aksesoris Fashion'),
            ]
            for category in categories:
                db.session.add(category)
            print(f"✅ {len(categories)} kategori contoh ditambahkan")
        
        db.session.commit()
        print("✅ Database berhasil diinisialisasi")
        return True
        
    except Exception as e:
        db.session.rollback()
        print(f"❌ Error inisialisasi database: {str(e)}")
        return False