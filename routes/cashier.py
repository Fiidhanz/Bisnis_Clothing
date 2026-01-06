# routes/cashier.py - VERSI FINAL PERBAIKAN
from flask import render_template, redirect, url_for, flash, jsonify, request, session
from flask_login import login_required, current_user
from models import (
    Product, Category, db, StockLog, Transaction, TransactionItem,
    ProductVariant, CashDrawer, CashDrawerLog, CashDenomination, User
)
from sqlalchemy import func, desc, or_, and_
from datetime import datetime, timedelta, date
import re
import json

def init_cashier_routes(app):
    """Initialize cashier routes"""
    
    
    # ================== HELPER FUNCTIONS ==================
    
    def get_active_cash_drawer():
        """Get active cash drawer - FIXED VERSION with timezone"""
        if not current_user.is_authenticated:
            return None
        
        try:
            import pytz
            from datetime import datetime
            
            # Gunakan waktu lokal Timor Leste (UTC+9)
            dili_tz = pytz.timezone('Asia/Dili')
            today_local = datetime.now(dili_tz).date()
            
            # Convert today local date to UTC for database query
            today_start_local = dili_tz.localize(
                datetime.combine(today_local, datetime.min.time())
            )
            today_start_utc = today_start_local.astimezone(pytz.UTC)
            
            today_end_local = dili_tz.localize(
                datetime.combine(today_local, datetime.max.time())
            )
            today_end_utc = today_end_local.astimezone(pytz.UTC)
            
            cash_drawer = CashDrawer.query.filter(
                CashDrawer.cashier_id == current_user.id,
                CashDrawer.status == 'open',
                CashDrawer.opened_at >= today_start_utc,
                CashDrawer.opened_at <= today_end_utc
            ).order_by(CashDrawer.opened_at.desc()).first()
            
            # Update duration jika ada
            if cash_drawer and cash_drawer.opened_at:
                # Hitung durasi dengan waktu lokal
                opened_at_local = cash_drawer.opened_at.replace(tzinfo=pytz.UTC).astimezone(dili_tz)
                now_local = datetime.now(dili_tz)
                
                if cash_drawer.status == 'open':
                    duration = now_local - opened_at_local
                elif cash_drawer.closed_at:
                    closed_at_local = cash_drawer.closed_at.replace(tzinfo=pytz.UTC).astimezone(dili_tz)
                    duration = closed_at_local - opened_at_local
                else:
                    duration = now_local - opened_at_local
                
                cash_drawer.duration_minutes = int(duration.total_seconds() // 60)
            
            return cash_drawer
        except Exception as e:
            app.logger.error(f"Error getting active cash drawer: {str(e)}")
            return None
    
    def close_cash_drawer_shift(cash_drawer, actual_cash, denominations=None, notes=None, user_id=None):
        """Close cash drawer shift - helper function"""
        if cash_drawer.status != 'open':
            return False, "Shift is not open"
        
        # Calculate expected cash
        cash_drawer.expected_cash = cash_drawer.opening_balance + cash_drawer.cash_in - cash_drawer.cash_out
        
        # Set closing values
        cash_drawer.actual_cash = actual_cash
        cash_drawer.closing_balance = actual_cash
        cash_drawer.difference = actual_cash - cash_drawer.expected_cash
        cash_drawer.notes = notes
        cash_drawer.closed_at = datetime.utcnow()
        cash_drawer.status = 'completed'
        
        # Update duration
        if cash_drawer.opened_at:
            duration = cash_drawer.closed_at - cash_drawer.opened_at
            cash_drawer.duration_minutes = int(duration.total_seconds() // 60)
        
        # Add denominations if provided
        if denominations:
            for denom in denominations:
                denomination = CashDenomination(
                    cash_drawer_id=cash_drawer.id,
                    denomination=denom['denomination'],
                    quantity=denom['quantity'],
                    total=denom['denomination'] * denom['quantity']
                )
                db.session.add(denomination)
        
        # Create closing log
        log = CashDrawerLog(
            cash_drawer_id=cash_drawer.id,
            transaction_type='closing',
            amount=actual_cash,
            description=f'Shift closed. Expected: {cash_drawer.expected_cash}, Actual: {actual_cash}',
            user_id=user_id or cash_drawer.cashier_id
        )
        db.session.add(log)
        
        return True, "Shift closed successfully"
    
    def get_sizes_from_sku(sku):
        """Parse sizes from SKU string"""
        if not sku:
            return []
        
        size_patterns = [
            r'-(S|M|L|XL|XXL|XXXL)$',
            r'-(28|30|32|34|36|38|40)$',
            r'_(S|M|L|XL|XXL|XXXL)$',
            r'_(28|30|32|34|36|38|40)$'
        ]
        
        for pattern in size_patterns:
            match = re.search(pattern, sku, re.IGNORECASE)
            if match:
                return [match.group(1).upper()]
        
        size_keywords = ['S', 'M', 'L', 'XL', 'XXL', 'XXXL', '28', '30', '32', '34', '36', '38', '40']
        found_sizes = []
        
        for size in size_keywords:
            size_pattern = rf'[-_]{size}(?![a-zA-Z0-9])'
            if re.search(size_pattern, sku, re.IGNORECASE):
                found_sizes.append(size.upper())
        
        return found_sizes if found_sizes else ['ONE SIZE']
    
    def format_currency(amount):
        """Format currency for display"""
        return f"{amount:,.0f}".replace(",", ".")
    
    # ================== EKSPOR FUNGSI KE JINJA ==================
    app.jinja_env.globals.update(get_sizes_from_sku=get_sizes_from_sku)
    app.jinja_env.globals.update(format_currency=format_currency)
    app.jinja_env.globals.update(min=min)
    app.jinja_env.globals.update(max=max)
    app.jinja_env.globals.update(len=len)
    
    # ================== CASHIER ROUTES ==================
    
    @app.route('/cashier/dashboard')
    @login_required
    def cashier_dashboard():
        """Cashier Dashboard - FIXED"""
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        
        import pytz
        from datetime import datetime, timezone
        
        # Get cash drawer status
        cash_drawer = get_active_cash_drawer()
        
        # Konversi waktu ke lokal untuk template
        if cash_drawer and cash_drawer.opened_at:
            dili_tz = pytz.timezone('Asia/Dili')
            opened_at_local = cash_drawer.opened_at.replace(
                tzinfo=pytz.UTC
            ).astimezone(dili_tz)
            
            # Hitung durasi manual untuk template
            now_local = datetime.now(dili_tz)
            duration = now_local - opened_at_local
            duration_minutes = int(duration.total_seconds() // 60)
            hours = duration_minutes // 60
            minutes = duration_minutes % 60
            
            # Tambahkan durasi ke cash_drawer untuk template
            cash_drawer.duration_display = f"{hours} jam {minutes} menit" if hours > 0 else f"{minutes} menit"
            cash_drawer.opened_at_time = opened_at_local.strftime('%H:%M')
        else:
            if cash_drawer:
                cash_drawer.duration_display = "0 menit"
                cash_drawer.opened_at_time = "-"
        
        # Get today's sales summary dengan timezone lokal
        dili_tz = pytz.timezone('Asia/Dili')
        today_local = datetime.now(dili_tz).date()
        
        # Konversi ke UTC untuk query
        today_start_local = dili_tz.localize(
            datetime.combine(today_local, datetime.min.time())
        )
        today_start_utc = today_start_local.astimezone(pytz.UTC)
        
        tomorrow_local = today_local + timedelta(days=1)
        tomorrow_start_local = dili_tz.localize(
            datetime.combine(tomorrow_local, datetime.min.time())
        )
        tomorrow_start_utc = tomorrow_start_local.astimezone(pytz.UTC)
        
        today_transactions = Transaction.query.filter(
            Transaction.created_at >= today_start_utc,
            Transaction.created_at < tomorrow_start_utc,
            Transaction.cashier_id == current_user.id,
            Transaction.status == 'completed'
        ).all()
        
        total_sales = sum(t.total_amount for t in today_transactions)
        total_transactions = len(today_transactions)
        total_items = sum(
            sum(item.quantity for item in t.items)
            for t in today_transactions
        )
        
        return render_template('cashier/dashboard.html', 
                            user=current_user,
                            total_sales=total_sales,
                            total_transactions=total_transactions,
                            total_items=total_items,
                            cash_drawer=cash_drawer,
                            current_year=datetime.now().year,
                            timezone='Asia/Dili')
    
    @app.route('/cashier/pos')
    @login_required
    def cashier_pos():
        """Point of Sale - FIXED VERSION dengan variant support"""
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        
        cash_drawer = get_active_cash_drawer()
        
        # STRICT VALIDATION: Only allow POS access with active shift
        if not cash_drawer:
            flash('❌ Anda harus membuka shift terlebih dahulu', 'error')
            return redirect(url_for('cashier_dashboard'))
        
        # Check if shift is for today
        today = datetime.utcnow().date()
        shift_date = cash_drawer.opened_at.date()
        
        if shift_date != today:
            flash('❌ Shift sudah kadaluarsa. Buka shift baru untuk hari ini.', 'error')
            return redirect(url_for('cashier_dashboard'))
        
        # Get products with variants
        products = Product.query.options(
            db.joinedload(Product.variants)
        ).filter_by(status='active').order_by(Product.name).limit(50).all()
        
        categories = Category.query.order_by(Category.name).all()
        
        return render_template('cashier/pos.html',
                            user=current_user,
                            products=products,
                            categories=categories,
                            cash_drawer=cash_drawer,
                            current_year=datetime.now().year)
    
    @app.route('/api/cashier/pos/check-shift')
    @login_required
    def check_shift_status():
        """Check if shift is active for POS"""
        cash_drawer = get_active_cash_drawer()
        
        if not cash_drawer:
            return jsonify({
                'success': False,
                'active': False,
                'message': 'Shift tidak aktif',
                'redirect': url_for('cashier_dashboard')
            })
        
        return jsonify({
            'success': True,
            'active': True,
            'drawer': {
                'id': cash_drawer.id,
                'opening_balance': cash_drawer.opening_balance,
                'opened_at': cash_drawer.opened_at.isoformat(),
                'cash_in': cash_drawer.cash_in
            },
            'message': 'Shift aktif'
        })
    
    @app.route('/cashier/shift')
    @login_required
    def cashier_shift():
        """Shift Management"""
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        
        # Get cash drawer history
        cash_drawers = CashDrawer.query.filter_by(
            cashier_id=current_user.id
        ).order_by(desc(CashDrawer.opened_at)).limit(10).all()
        
        # Check if has active drawer
        active_drawer = get_active_cash_drawer()
        
        return render_template('cashier/shift.html',
                             user=current_user,
                             cash_drawers=cash_drawers,
                             active_drawer=active_drawer,
                             current_year=datetime.now().year)
    
    # ================== API ENDPOINTS ==================
    
    @app.route('/api/cashier/products/<int:product_id>/stock')
    @login_required
    def get_product_stock(product_id):
        """Get product stock"""
        try:
            product = Product.query.get(product_id)
            
            if not product:
                return jsonify({'success': False, 'message': 'Product not found'}), 404
            
            return jsonify({
                'success': True,
                'stock': product.stock,
                'product_name': product.name
            })
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    
    
    
    
    
    
    
    
    @app.route('/api/cashier/products/<int:product_id>/variants')
    @login_required
    def get_product_variants(product_id):
        """Ambil variant - PAKAI FIELD YANG ADA DI MODEL"""
        variants = ProductVariant.query.filter_by(product_id=product_id).all()
        
        data = []
        for v in variants:
            data.append({
                'id': v.id,
                'name': v.name,          # ini ada
                'price': float(v.price), # ini ada  
                'stock': v.stock,        # ini ada
                'sku': v.sku or '',      # ini ada
                # size gak ada di model, jadi skip
            })
        
        return jsonify({
            'success': True,
            'variants': data
        })
    
    
    
        # Tambahkan di routes/cashier.py sebelum fungsi init_cashier_routes
    def check_database_variants():
        """Debug function to check variant data"""
        from models import db, Product, ProductVariant
        
        print("\n" + "="*50)
        print("🔍 DEBUG DATABASE CHECK")
        print("="*50)
        
        # Cek total produk
        total_products = Product.query.count()
        print(f"📦 Total Products: {total_products}")
        
        # Cek produk dengan variant
        products_with_variants = []
        all_products = Product.query.all()
        
        for product in all_products:
            variant_count = len(product.variants)
            if variant_count > 0:
                products_with_variants.append(product)
                print(f"✅ Product '{product.name}' has {variant_count} variants")
                for variant in product.variants:
                    print(f"   ├─ Variant: {variant.name}")
                    print(f"   ├─ Size: {variant.size}")
                    print(f"   ├─ Price: {variant.price}")
                    print(f"   └─ Stock: {variant.stock}")
        
        print(f"\n📊 Total products with variants: {len(products_with_variants)}")
        print("="*50)
    
    
    
    @app.route('/api/cashier/products')
    @login_required
    def cashier_api_products():
        """API untuk mendapatkan data produk dengan variant"""
        products = Product.query.options(
            db.joinedload(Product.variants)
        ).filter_by(status='active').order_by(Product.name).all()
        
        result = []
        for product in products:
            product_data = {
                'id': product.id,
                'name': product.name,
                'price': product.price,
                'stock': product.stock or 0,
                'category': product.category.name if product.category else 'Uncategorized',
                'category_id': product.category_id,
                'sku': product.sku,
                'brand': product.brand,
                'has_variants': len(product.variants) > 0,
                'variants': [],
                'sizes': get_sizes_from_sku(product.sku),
                'image': product.image,  # TAMBAHKAN INI
                'image_url': product.image if product.image and product.image.startswith('http') else None  # URL lengkap
            }
            
            # Add variants if exist
            for variant in product.variants:
                product_data['variants'].append({
                    'id': variant.id,
                    'name': variant.name,
                    'price': variant.price,
                    'stock': variant.stock or 0,
                    'sku': variant.sku,
                    'barcode': variant.barcode,
                    'is_low_stock': variant.is_low_stock
                })
            
            result.append(product_data)
        
        return jsonify(result)
    
    
    
    def get_product_image_url(image_path):
        """Get proper image URL for product"""
        if not image_path:
            return None
        
        if image_path.startswith('http://') or image_path.startswith('https://'):
            return image_path
        
        # Jika menggunakan penyimpanan lokal
        if image_path.startswith('/'):
            return image_path
        
        # Default: simpan di static/uploads
        return f"/static/uploads/{image_path}"
        
    
    
    
    @app.route('/api/cashier/products/search', methods=['GET'])
    @login_required
    def cashier_search_products():
        """Search products by name, SKU, or barcode - dengan variant support"""
        try:
            query = request.args.get('q', '').strip()
            search_by = request.args.get('by', 'name')
            
            if not query:
                return jsonify({'success': True, 'products': []})
            
            if search_by == 'barcode':
                # Search by barcode in variants
                variants = ProductVariant.query.filter(
                    ProductVariant.barcode.ilike(f'%{query}%')
                ).options(db.joinedload(ProductVariant.product)).all()
                
                result = []
                for variant in variants:
                    product = variant.product
                    result.append({
                        'id': product.id,
                        'variant_id': variant.id,
                        'name': f"{product.name} - {variant.name}",
                        'price': variant.price,
                        'stock': variant.stock or 0,
                        'category': product.category.name if product.category else 'Uncategorized',
                        'sku': variant.sku or product.sku,
                        'barcode': variant.barcode,
                        'is_variant': True,
                        'variant_name': variant.name
                    })
                return jsonify({'success': True, 'products': result})
            
            elif search_by == 'sku':
                # Search in both product SKU and variant SKU
                products = Product.query.filter(
                    Product.sku.ilike(f'%{query}%')
                ).options(db.joinedload(Product.variants)).all()
                
                variants = ProductVariant.query.filter(
                    ProductVariant.sku.ilike(f'%{query}%')
                ).options(db.joinedload(ProductVariant.product)).all()
                
                result = []
                for product in products:
                    result.append({
                        'id': product.id,
                        'name': product.name,
                        'price': product.price,
                        'stock': product.stock or 0,
                        'category': product.category.name if product.category else 'Uncategorized',
                        'sku': product.sku,
                        'is_variant': False
                    })
                
                for variant in variants:
                    product = variant.product
                    result.append({
                        'id': product.id,
                        'variant_id': variant.id,
                        'name': f"{product.name} - {variant.name}",
                        'price': variant.price,
                        'stock': variant.stock or 0,
                        'category': product.category.name if product.category else 'Uncategorized',
                        'sku': variant.sku,
                        'is_variant': True,
                        'variant_name': variant.name
                    })
                
                return jsonify({'success': True, 'products': result})
            
            else:
                # Search by name (include variants)
                products = Product.query.filter(
                    Product.name.ilike(f'%{query}%')
                ).options(db.joinedload(Product.variants)).all()
                
                result = []
                for product in products:
                    if product.variants:
                        for variant in product.variants:
                            result.append({
                                'id': product.id,
                                'variant_id': variant.id,
                                'name': f"{product.name} - {variant.name}",
                                'price': variant.price,
                                'stock': variant.stock or 0,
                                'category': product.category.name if product.category else 'Uncategorized',
                                'sku': variant.sku or product.sku,
                                'is_variant': True,
                                'variant_name': variant.name
                            })
                    else:
                        result.append({
                            'id': product.id,
                            'name': product.name,
                            'price': product.price,
                            'stock': product.stock or 0,
                            'category': product.category.name if product.category else 'Uncategorized',
                            'sku': product.sku,
                            'is_variant': False
                        })
                
                return jsonify({'success': True, 'products': result})
                
        except Exception as e:
            app.logger.error(f'Search error: {str(e)}')
            return jsonify({'success': False, 'message': 'Error searching products'}), 500
    
    @app.route('/api/cashier/transaction', methods=['POST'])
    @login_required
    def cashier_create_transaction():
        """Create new transaction - FIXED VERSION dengan pengurangan stok variant yang benar"""
        try:
            # Cek apakah shift aktif
            cash_drawer = get_active_cash_drawer()
            if not cash_drawer:
                return jsonify({'success': False, 'message': 'Buka laci kas terlebih dahulu!'}), 400
            
            # Ambil data dari request
            data = request.get_json()
            
            if not data or 'items' not in data or len(data['items']) == 0:
                return jsonify({'success': False, 'message': 'Tidak ada item dalam transaksi'}), 400
            
            items = data.get('items', [])
            subtotal = float(data.get('subtotal', 0))
            discount = float(data.get('discount', 0))
            total = float(data.get('total', 0))
            paid = float(data.get('paid', 0))
            change = float(data.get('change', 0))
            payment_method = data.get('payment_method', 'cash')
            
            # Validasi pembayaran
            if paid < total:
                return jsonify({'success': False, 'message': f'Pembayaran kurang Rp {format_currency(total - paid)}'}), 400
            
            # Generate kode transaksi
            today = datetime.now()
            date_str = today.strftime('%Y%m%d')
            
            last_transaction = Transaction.query.filter(
                Transaction.transaction_code.like(f'TRX{date_str}%')
            ).order_by(desc(Transaction.id)).first()
            
            next_num = 1
            if last_transaction:
                try:
                    last_code = last_transaction.transaction_code
                    last_num = int(last_code[-4:]) if last_code else 0
                    next_num = last_num + 1
                except:
                    next_num = 1
            
            transaction_code = f"TRX{date_str}{next_num:04d}"
            
            # Buat transaksi
            transaction = Transaction(
                transaction_code=transaction_code,
                cashier_id=current_user.id,
                subtotal=subtotal,
                discount=discount,
                total_amount=total,
                amount_paid=paid,
                change_amount=change,
                payment_method=payment_method,
                status='completed'
            )
            
            db.session.add(transaction)
            db.session.flush()  # Dapatkan ID transaksi
            
            # PROSES SETIAP ITEM DENGAN VARIANT SUPPORT
            for item in items:
                product_id = item.get('product_id')
                variant_id = item.get('variant_id')
                quantity = int(item.get('quantity', 0))
                price = float(item.get('price', 0))
                item_name = item.get('name', '')
                
                # JIKA ADA VARIANT_ID (PRODUK DENGAN VARIANT)
                if variant_id and variant_id != 'null' and variant_id != 'undefined':
                    # Cari variant yang dipilih
                    variant = ProductVariant.query.get(variant_id)
                    
                    if not variant:
                        db.session.rollback()
                        return jsonify({'success': False, 'message': f'Variant tidak ditemukan: {item_name}'}), 400
                    
                    # CEK STOK VARIANT
                    if variant.stock is not None:
                        if variant.stock < quantity:
                            db.session.rollback()
                            return jsonify({'success': False, 'message': f'Stok variant tidak mencukupi: {item_name}. Stok tersisa: {variant.stock}'}), 400
                        
                        # Simpan stok sebelumnya untuk log
                        previous_stock = variant.stock
                        
                        # KURANGI STOK VARIANT - INI YANG PENTING
                        variant.stock -= quantity
                        
                        # Update timestamp
                        variant.updated_at = datetime.utcnow()
                        
                        # Buat log stok untuk variant
                        stock_log = StockLog(
                            product_id=variant.product_id,
                            variant_id=variant.id,
                            product_name=f"{variant.product.name} - {variant.name}",
                            type='reduce',
                            amount=quantity,
                            reason='sale',
                            previous_stock=previous_stock,
                            new_stock=variant.stock,
                            note=f'Transaksi {transaction_code}',
                            created_by=current_user.id
                        )
                        db.session.add(stock_log)
                        print(f"✅ Variant stock reduced: {variant.name}, ID: {variant.id}, From: {previous_stock}, To: {variant.stock}")
                    
                    # Buat item transaksi dengan variant_id
                    transaction_item = TransactionItem(
                        transaction_id=transaction.id,
                        product_id=variant.product_id,  # ID produk utama
                        variant_id=variant.id,          # ID variant yang dipilih
                        product_name=item_name,
                        quantity=quantity,
                        price=price,
                        subtotal=price * quantity
                    )
                    db.session.add(transaction_item)
                    
                # JIKA TIDAK ADA VARIANT (PRODUK UTAMA SAJA)
                else:
                    product = Product.query.get(product_id)
                    if not product:
                        db.session.rollback()
                        return jsonify({'success': False, 'message': f'Produk tidak ditemukan: {item_name}'}), 400
                    
                    # CEK STOK PRODUK UTAMA
                    if product.stock is not None:
                        if product.stock < quantity:
                            db.session.rollback()
                            return jsonify({'success': False, 'message': f'Stok produk tidak mencukupi: {item_name}. Stok tersisa: {product.stock}'}), 400
                        
                        old_stock = product.stock
                        product.stock -= quantity
                        
                        # Buat log stok untuk produk utama
                        stock_log = StockLog(
                            product_id=product.id,
                            product_name=product.name,
                            type='reduce',
                            amount=quantity,
                            reason='sale',
                            previous_stock=old_stock,
                            new_stock=product.stock,
                            note=f'Transaksi {transaction_code}',
                            created_by=current_user.id
                        )
                        db.session.add(stock_log)
                        print(f"✅ Product stock reduced: {product.name}, ID: {product.id}, From: {old_stock}, To: {product.stock}")
                    
                    # Buat item transaksi tanpa variant_id
                    transaction_item = TransactionItem(
                        transaction_id=transaction.id,
                        product_id=product.id,
                        product_name=item_name,
                        quantity=quantity,
                        price=price,
                        subtotal=price * quantity
                    )
                    db.session.add(transaction_item)
            
            # Update cash drawer jika pembayaran cash
            if payment_method == 'cash':
                cash_drawer.cash_in += total
                
                drawer_log = CashDrawerLog(
                    cash_drawer_id=cash_drawer.id,
                    transaction_type='sale',
                    amount=total,
                    description=f'Transaksi {transaction_code}',
                    user_id=current_user.id
                )
                db.session.add(drawer_log)
            
            # Commit semua perubahan ke database
            db.session.commit()
            
            print(f"✅ Transaction completed: {transaction_code}, Items: {len(items)}")
            
            return jsonify({
                'success': True,
                'message': 'Transaksi berhasil diproses!',
                'transaction': {
                    'code': transaction_code,
                    'id': transaction.id,
                    'total': total
                }
            })
            
        except Exception as e:
            db.session.rollback()
            print(f"🔥 Error in cashier_create_transaction: {str(e)}")
            import traceback
            traceback.print_exc()
            
            return jsonify({'success': False, 'message': f'Terjadi kesalahan: {str(e)}'}), 500
    
    @app.route('/api/cashier/cash-drawer/status')
    @login_required
    def cashier_get_cash_drawer_status():
        """Get cash drawer status - FIXED untuk waktu lokal"""
        cash_drawer = get_active_cash_drawer()
        
        if not cash_drawer:
            return jsonify({
                'success': True,
                'status': 'closed',
                'message': 'Laci kas tertutup'
            })
        
        expected_cash = cash_drawer.opening_balance + cash_drawer.cash_in - cash_drawer.cash_out
        
        # Konversi waktu ke Timor Leste (UTC+9) untuk frontend
        import pytz
        dili_tz = pytz.timezone('Asia/Dili')
        
        if cash_drawer.opened_at:
            opened_at_local = cash_drawer.opened_at.replace(
                tzinfo=pytz.UTC
            ).astimezone(dili_tz)
            opened_at_str = opened_at_local.isoformat()
        else:
            opened_at_str = None
        
        # Hitung durasi dalam detik
        duration_seconds = 0
        if cash_drawer.opened_at:
            now_utc = datetime.utcnow().replace(tzinfo=pytz.UTC)
            opened_at_utc = cash_drawer.opened_at.replace(tzinfo=pytz.UTC)
            duration_seconds = int((now_utc - opened_at_utc).total_seconds())
        
        return jsonify({
            'success': True,
            'status': 'open',
            'drawer': {
                'id': cash_drawer.id,
                'drawer_number': cash_drawer.drawer_number,
                'opening_balance': cash_drawer.opening_balance,
                'cash_in': cash_drawer.cash_in,
                'cash_out': cash_drawer.cash_out,
                'expected_cash': expected_cash,
                'opened_at': opened_at_str,  # Kirim waktu lokal
                'opened_at_utc': cash_drawer.opened_at.isoformat() if cash_drawer.opened_at else None,
                'duration_seconds': duration_seconds,  # Durasi dalam detik
                'timezone': 'Asia/Dili'
            }
        })
        
        
        
    
    @app.route('/api/cashier/products/stock/batch', methods=['POST'])
    @login_required
    def get_product_stock_batch():
        """Get stock for multiple products at once"""
        try:
            data = request.get_json()
            product_ids = data.get('product_ids', [])
            
            stocks = []
            for product_id in product_ids:
                product = Product.query.get(product_id)
                if product:
                    stocks.append({
                        'product_id': product.id,
                        'stock': product.stock,
                        'is_low_stock': product.is_low_stock
                    })
            
            return jsonify({
                'success': True,
                'stocks': stocks
            })
        except Exception as e:
            app.logger.error(f'Batch stock error: {str(e)}')
            return jsonify({
                'success': False,
                'message': 'Error getting batch stock'
            }), 500
    
    def cleanup_duplicate_open_shifts():
        """Bersihkan shift open yang duplicate (run once after fix)"""
        try:
            # Get all users with multiple open shifts
            from sqlalchemy import func
            result = db.session.query(
                CashDrawer.cashier_id,
                func.count(CashDrawer.id).label('count')
            ).filter(
                CashDrawer.status == 'open'
            ).group_by(CashDrawer.cashier_id).having(
                func.count(CashDrawer.id) > 1
            ).all()
            
            for cashier_id, count in result:
                # Get all open shifts for this user, keep newest
                shifts = CashDrawer.query.filter(
                    CashDrawer.cashier_id == cashier_id,
                    CashDrawer.status == 'open'
                ).order_by(CashDrawer.opened_at.desc()).all()
                
                # Close all except the newest
                for shift in shifts[1:]:
                    shift.status = 'closed'
                    shift.closed_at = datetime.utcnow()
                    shift.notes = (shift.notes or '') + ' [Auto-closed: duplicate cleanup]'
                
                print(f"✅ Cleaned {len(shifts)-1} duplicate shifts for user {cashier_id}")
            
            db.session.commit()
            return True
        except Exception as e:
            db.session.rollback()
            print(f"❌ Cleanup error: {str(e)}")
            return False
    
    @app.route('/api/cashier/cash-drawer/open', methods=['POST'])
    @login_required
    def cashier_open_cash_drawer():
        """Open new shift - FIXED VERSION dengan waktu lokal"""
        try:
            import pytz
            from datetime import datetime
            
            data = request.get_json()
            opening_balance = float(data.get('opening_balance', 0))
            
            # Timezone Timor Leste
            dili_tz = pytz.timezone('Asia/Dili')
            today_local = datetime.now(dili_tz).date()
            
            # 1. CHECK FOR EXISTING OPEN SHIFT FOR TODAY (dalam waktu lokal)
            today_start_local = dili_tz.localize(
                datetime.combine(today_local, datetime.min.time())
            )
            today_start_utc = today_start_local.astimezone(pytz.UTC)
            
            today_end_local = dili_tz.localize(
                datetime.combine(today_local, datetime.max.time())
            )
            today_end_utc = today_end_local.astimezone(pytz.UTC)
            
            existing_open = CashDrawer.query.filter(
                CashDrawer.cashier_id == current_user.id,
                CashDrawer.status == 'open',
                CashDrawer.opened_at >= today_start_utc,
                CashDrawer.opened_at <= today_end_utc
            ).first()
            
            if existing_open:
                return jsonify({
                    'success': False,
                    'message': 'Anda sudah memiliki shift aktif hari ini. Tutup shift terlebih dahulu.'
                }), 400
            
            # 2. CREATE NEW SHIFT dengan waktu UTC yang benar
            now_utc = datetime.utcnow()
            
            cash_drawer = CashDrawer(
                cashier_id=current_user.id,
                opening_balance=opening_balance,
                status='open',
                opened_at=now_utc,
                cash_in=0.0,
                cash_out=0.0,
                duration_minutes=0
            )
            
            db.session.add(cash_drawer)
            db.session.flush()
            
            # 3. CREATE OPENING LOG
            drawer_log = CashDrawerLog(
                cash_drawer_id=cash_drawer.id,
                transaction_type='opening',
                amount=opening_balance,
                description='Buka shift baru',
                user_id=current_user.id
            )
            db.session.add(drawer_log)
            
            db.session.commit()
            
            # Konversi ke waktu lokal untuk response
            opened_at_local = now_utc.replace(tzinfo=pytz.UTC).astimezone(dili_tz)
            
            return jsonify({
                'success': True,
                'message': 'Shift baru berhasil dibuka!',
                'drawer': {
                    'id': cash_drawer.id,
                    'drawer_number': cash_drawer.drawer_number,
                    'opening_balance': opening_balance,
                    'opened_at': opened_at_local.isoformat(),  # Kirim waktu lokal
                    'opened_at_time': opened_at_local.strftime('%H:%M'),
                    'duration_minutes': 0,
                    'timezone': 'Asia/Dili'
                }
            })
            
        except Exception as e:
            db.session.rollback()
            return jsonify({
                'success': False,
                'message': f'Error: {str(e)}'
            }), 500
    
    @app.route('/api/cashier/cash-drawer/close', methods=['POST'])
    @login_required
    def cashier_close_cash_drawer():
        """Close shift - FIXED VERSION"""
        try:
            import pytz
            
            data = request.get_json()
            actual_cash = float(data.get('actual_cash', 0))
            denominations = data.get('denominations', [])
            notes = data.get('notes', '')
            
            cash_drawer = get_active_cash_drawer()
            if not cash_drawer:
                return jsonify({
                    'success': False,
                    'message': 'Tidak ada shift aktif'
                }), 400
            
            # Use helper function
            success, message = close_cash_drawer_shift(
                cash_drawer=cash_drawer,
                actual_cash=actual_cash,
                denominations=denominations,
                notes=notes,
                user_id=current_user.id
            )
            
            if not success:
                return jsonify({
                    'success': False,
                    'message': message
                }), 400
            
            db.session.commit()
            
            # Konversi waktu ke lokal untuk response
            dili_tz = pytz.timezone('Asia/Dili')
            
            if cash_drawer.opened_at:
                opened_at_local = cash_drawer.opened_at.replace(
                    tzinfo=pytz.UTC
                ).astimezone(dili_tz)
            else:
                opened_at_local = None
            
            if cash_drawer.closed_at:
                closed_at_local = cash_drawer.closed_at.replace(
                    tzinfo=pytz.UTC
                ).astimezone(dili_tz)
            else:
                closed_at_local = None
            
            return jsonify({
                'success': True,
                'message': 'Shift berhasil ditutup! 🎉',
                'summary': {
                    'drawer_number': cash_drawer.drawer_number,
                    'opening_balance': cash_drawer.opening_balance,
                    'cash_in': cash_drawer.cash_in,
                    'cash_out': cash_drawer.cash_out,
                    'expected_cash': cash_drawer.expected_cash,
                    'actual_cash': cash_drawer.actual_cash,
                    'difference': cash_drawer.difference,
                    'duration_minutes': cash_drawer.duration_minutes,
                    'status': cash_drawer.status,
                    'opened_at': opened_at_local.isoformat() if opened_at_local else None,
                    'closed_at': closed_at_local.isoformat() if closed_at_local else None,
                    'timezone': 'Asia/Dili'
                }
            })
            
        except Exception as e:
            db.session.rollback()
            return jsonify({
                'success': False,
                'message': f'Error: {str(e)}'
            }), 500
    
    @app.route('/api/cashier/checkout', methods=['POST'])
    @login_required
    def cashier_checkout():
        data = request.get_json()

        for item in data['items']:
            if item.get('variant_id'):
                variant = ProductVariant.query.get(item['variant_id'])
                if variant.stock < item['quantity']:
                    return jsonify(success=False, message='Stok variant habis')
                variant.stock -= item['quantity']
            else:
                product = Product.query.get(item['id'])
                if product.stock < item['quantity']:
                    return jsonify(success=False, message='Stok produk habis')
                product.stock -= item['quantity']

        db.session.commit()

        return jsonify(success=True)
    
    # ================== OTHER ROUTES ==================
    
    @app.route('/api/cashier/activity/transactions')
    @login_required
    def cashier_activity_transactions():
        """Get transactions for activity page - REAL DATA"""
        try:
            # Get active cash drawer
            cash_drawer = get_active_cash_drawer()
            
            if not cash_drawer:
                return jsonify({
                    'success': False,
                    'message': 'Tidak ada shift aktif',
                    'transactions': []
                })
            
            # Get query parameters
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 10, type=int)
            status_filter = request.args.get('status', 'all')
            payment_filter = request.args.get('payment', 'all')
            date_filter = request.args.get('date', '')
            search_query = request.args.get('search', '')
            
            # Build query
            query = Transaction.query.filter_by(cashier_id=current_user.id)
            
            # Filter by status
            if status_filter != 'all':
                query = query.filter_by(status=status_filter)
            
            # Filter by payment method
            if payment_filter != 'all':
                query = query.filter_by(payment_method=payment_filter)
            
            # Filter by date
            if date_filter:
                if date_filter != 'all':
                    try:
                        filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
                        next_day = filter_date + timedelta(days=1)
                        query = query.filter(
                            Transaction.created_at >= filter_date,
                            Transaction.created_at < next_day
                        )
                    except:
                        pass
            
            # Search by transaction code
            if search_query:
                query = query.filter(
                    Transaction.transaction_code.ilike(f'%{search_query}%')
                )
            
            # Order by creation date (newest first)
            query = query.order_by(desc(Transaction.created_at))
            
            # Pagination
            paginated = query.paginate(page=page, per_page=per_page, error_out=False)
            
            # Format response
            transactions_data = []
            for transaction in paginated.items:
                # Get transaction items
                items_data = []
                for item in transaction.items:
                    items_data.append({
                        'id': item.id,
                        'product_name': item.product_name,
                        'quantity': item.quantity,
                        'price': item.price,
                        'subtotal': item.subtotal
                    })
                
                transactions_data.append({
                    'id': transaction.id,
                    'transaction_code': transaction.transaction_code,
                    'customer': 'Pelanggan',
                    'cashier': transaction.cashier.username,
                    'subtotal': transaction.subtotal,
                    'discount': transaction.discount,
                    'total_amount': transaction.total_amount,
                    'amount_paid': transaction.amount_paid,
                    'change_amount': transaction.change_amount,
                    'payment_method': transaction.payment_method,
                    'status': transaction.status,
                    'created_at': transaction.created_at.isoformat(),
                    'items': items_data,
                    'items_count': len(items_data)
                })
            
            return jsonify({
                'success': True,
                'transactions': transactions_data,
                'total': paginated.total,
                'pages': paginated.pages,
                'current_page': paginated.page,
                'per_page': paginated.per_page,
                'has_next': paginated.has_next,
                'has_prev': paginated.has_prev
            })
            
        except Exception as e:
            app.logger.error(f'Activity transactions error: {str(e)}')
            return jsonify({
                'success': False,
                'message': 'Error loading transactions'
            }), 500
    
    @app.route('/api/cashier/activity/stats')
    @login_required
    def cashier_activity_stats():
        """Get activity statistics - REAL DATA"""
        try:
            cash_drawer = get_active_cash_drawer()
            
            if not cash_drawer:
                return jsonify({
                    'success': False,
                    'message': 'Tidak ada shift aktif',
                    'stats': {
                        'total_sales': 0,
                        'total_transactions': 0,
                        'total_items': 0,
                        'cash_sales': 0,
                        'transfer_sales': 0,
                        'avg_transaction': 0
                    }
                })
            
            # Get date filter
            date_filter = request.args.get('date', '')
            
            # Build query
            query = Transaction.query.filter_by(
                cashier_id=current_user.id,
                status='completed'
            )
            
            # Filter by date
            if date_filter:
                try:
                    filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
                    next_day = filter_date + timedelta(days=1)
                    query = query.filter(
                        Transaction.created_at >= filter_date,
                        Transaction.created_at < next_day
                    )
                except:
                    pass
            
            # Get today's stats
            today = date.today()
            tomorrow = today + timedelta(days=1)
            
            today_query = Transaction.query.filter(
                Transaction.cashier_id == current_user.id,
                Transaction.status == 'completed',
                Transaction.created_at >= today,
                Transaction.created_at < tomorrow
            )
            
            # Calculate stats
            all_transactions = query.all()
            today_transactions = today_query.all()
            
            total_sales = sum(t.total_amount for t in all_transactions)
            total_transactions = len(all_transactions)
            
            # Calculate total items sold
            total_items = 0
            for t in all_transactions:
                total_items += sum(item.quantity for item in t.items)
            
            # Calculate by payment method
            cash_transactions = [t for t in all_transactions if t.payment_method == 'cash']
            transfer_transactions = [t for t in all_transactions if t.payment_method == 'transfer']
            
            cash_sales = sum(t.total_amount for t in cash_transactions)
            transfer_sales = sum(t.total_amount for t in transfer_transactions)
            
            # Calculate average transaction
            avg_transaction = total_sales / total_transactions if total_transactions > 0 else 0
            
            # Yesterday comparison
            yesterday = today - timedelta(days=1)
            yesterday_query = Transaction.query.filter(
                Transaction.cashier_id == current_user.id,
                Transaction.status == 'completed',
                Transaction.created_at >= yesterday,
                Transaction.created_at < today
            )
            yesterday_transactions = yesterday_query.all()
            yesterday_sales = sum(t.total_amount for t in yesterday_transactions)
            
            change_percent = 0
            if yesterday_sales > 0:
                change_percent = ((total_sales - yesterday_sales) / yesterday_sales) * 100
            elif total_sales > 0:
                change_percent = 100
            
            return jsonify({
                'success': True,
                'stats': {
                    'total_sales': total_sales,
                    'total_transactions': total_transactions,
                    'total_items': total_items,
                    'cash_sales': cash_sales,
                    'transfer_sales': transfer_sales,
                    'avg_transaction': avg_transaction,
                    'change_percent': change_percent,
                    'today_transactions': len(today_transactions)
                }
            })
            
        except Exception as e:
            app.logger.error(f'Activity stats error: {str(e)}')
            return jsonify({
                'success': False,
                'message': 'Error loading statistics'
            }), 500
    
    @app.route('/cashier/activity')
    @login_required
    def cashier_activity():
        """Cashier Activity Log"""
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        
        return render_template('cashier/activity.html', 
                            user=current_user,
                            current_year=datetime.now().year)
    
    @app.route('/api/cashier/transaction/<int:transaction_id>')
    @login_required
    def get_transaction_detail(transaction_id):
        """Get detailed transaction information - FIXED FOR MISSING SKU"""
        try:
            print(f"🔍 DEBUG: Getting transaction detail for ID: {transaction_id}")
            
            # Gunakan options untuk memuat relationships
            transaction = db.session.query(Transaction).\
                options(db.joinedload(Transaction.cashier)).\
                options(db.joinedload(Transaction.items)).\
                get(transaction_id)
            
            if not transaction:
                return jsonify({
                    'success': False,
                    'message': f'Transaksi ID {transaction_id} tidak ditemukan'
                }), 404
            
            print(f"✅ DEBUG: Found transaction: {transaction.transaction_code}")
            
            # Check permission
            if transaction.cashier_id != current_user.id and current_user.role != 'admin':
                return jsonify({
                    'success': False,
                    'message': 'Anda tidak memiliki akses ke transaksi ini'
                }), 403
            
            # Format items dengan penanganan SKU yang benar
            items_data = []
            if transaction.items:
                for item in transaction.items:
                    print(f"   📦 Processing item: {item.product_name}")
                    
                    # Data dasar item
                    item_data = {
                        'id': item.id,
                        'product_name': item.product_name,
                        'quantity': item.quantity,
                        'price': float(item.price) if item.price else 0,
                        'subtotal': float(item.subtotal) if item.subtotal else 0,
                        'variant_name': None,
                        'sku': None
                    }
                    
                    # Get product info
                    product_info = {}
                    if item.product_id:
                        product = Product.query.get(item.product_id)
                        if product:
                            product_info = {
                                'id': product.id,
                                'name': product.name,
                                # Product tidak punya SKU, jadi kosongkan atau gunakan field lain
                                'code': product.sku if hasattr(product, 'sku') else ''
                            }
                            item_data['product'] = product_info
                    
                    # Get variant info - HATI: field variant_id mungkin tidak ada
                    if hasattr(item, 'variant_id') and item.variant_id:
                        variant = ProductVariant.query.get(item.variant_id)
                        if variant:
                            # Variant punya SKU
                            item_data['variant'] = {
                                'id': variant.id,
                                'name': variant.name,
                                'sku': variant.sku or ''  # SKU ada di variant
                            }
                            item_data['variant_name'] = variant.name
                            item_data['sku'] = variant.sku or ''
                            print(f"     Found variant: {variant.name}, SKU: {variant.sku}")
                    
                    # Jika tidak ada variant, coba parse dari product_name
                    if not item_data['variant_name'] and '-' in item.product_name:
                        # Coba split product_name seperti "Jaket Hitam - XL"
                        parts = item.product_name.split(' - ')
                        if len(parts) >= 2:
                            item_data['variant_name'] = parts[-1].strip()
                            item_data['product_name'] = parts[0].strip()
                    
                    items_data.append(item_data)
            else:
                print(f"   ⚠️ No items found for transaction {transaction_id}")
            
            # Get cashier name safely
            cashier_name = 'Unknown'
            if transaction.cashier:
                cashier_name = transaction.cashier.username
            else:
                cashier = User.query.get(transaction.cashier_id)
                if cashier:
                    cashier_name = cashier.username
            
            # Build response
            transaction_data = {
                'id': transaction.id,
                'transaction_code': transaction.transaction_code,
                'customer': 'Pelanggan',
                'cashier': cashier_name,
                'subtotal': float(transaction.subtotal) if transaction.subtotal else 0,
                'discount': float(transaction.discount) if transaction.discount else 0,
                'total_amount': float(transaction.total_amount) if transaction.total_amount else 0,
                'amount_paid': float(transaction.amount_paid) if transaction.amount_paid else 0,
                'change_amount': float(transaction.change_amount) if transaction.change_amount else 0,
                'payment_method': transaction.payment_method or 'cash',
                'status': transaction.status or 'completed',
                'created_at': transaction.created_at.isoformat() if transaction.created_at else None,
                'items': items_data,
                'items_count': len(items_data)
            }
            
            print(f"✅ DEBUG: Successfully prepared transaction data with {len(items_data)} items")
            
            return jsonify({
                'success': True,
                'transaction': transaction_data
            })
            
        except Exception as e:
            print(f"🔥 DEBUG: Error in get_transaction_detail: {str(e)}")
            import traceback
            traceback.print_exc()
            
            return jsonify({
                'success': False,
                'message': f'Error: {str(e)}'
            }), 500
    
    @app.route('/cashier/inventory')
    @login_required
    def cashier_inventory():
        """Cashier Inventory View dengan pagination"""
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        
        # Get query parameters
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 25, type=int)
        search_query = request.args.get('search', '').strip()
        category_id = request.args.get('category', '')
        stock_status = request.args.get('stock_status', '')
        
        # Build query
        query = Product.query.options(db.joinedload(Product.variants))
        
        # Apply search filter
        if search_query:
            query = query.filter(
                or_(
                    Product.name.ilike(f'%{search_query}%'),
                    Product.sku.ilike(f'%{search_query}%'),
                    Product.description.ilike(f'%{search_query}%')
                )
            )
        
        # Apply category filter
        if category_id:
            query = query.filter(Product.category_id == int(category_id))
        
        # Apply stock status filter
        if stock_status:
            if stock_status == 'low':
                query = query.filter(
                    and_(
                        Product.stock <= Product.low_stock_alert,
                        Product.stock > 0
                    )
                )
            elif stock_status == 'critical':
                query = query.filter(Product.stock <= 5)
            elif stock_status == 'out':
                query = query.filter(Product.stock == 0)
        
        # Order by name
        query = query.order_by(Product.name)
        
        # Paginate results
        products_paginated = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        # Get all categories for filter dropdown
        categories = Category.query.order_by(Category.name).all()
        
        return render_template('cashier/inventory.html',
                            user=current_user,
                            products=products_paginated,
                            categories=categories,
                            search_query=search_query,
                            selected_category_id=category_id,
                            stock_status=stock_status,
                            per_page=per_page,
                            total_products=products_paginated.total,
                            current_year=datetime.now().year)
    
    @app.route('/api/cashier/dashboard/summary')
    @login_required
    def dashboard_summary():
        """Get dashboard summary data - FIXED VERSION"""
        try:
            cash_drawer = get_active_cash_drawer()
            shift_active = cash_drawer is not None
            
            # TODAY'S DATE FOR FILTERING (gunakan waktu lokal Timor Leste)
            from datetime import datetime, timezone, timedelta
            import pytz
            
            # Timezone Timor Leste (UTC+9)
            dili_tz = pytz.timezone('Asia/Dili')
            
            today = datetime.now(dili_tz).date()
            tomorrow = today + timedelta(days=1)
            
            # Konversi ke UTC untuk query database
            today_start_utc = dili_tz.localize(
                datetime.combine(today, datetime.min.time())
            ).astimezone(pytz.UTC)
            
            tomorrow_start_utc = dili_tz.localize(
                datetime.combine(tomorrow, datetime.min.time())
            ).astimezone(pytz.UTC)
            
            # GET TODAY'S TRANSACTIONS FOR THIS CASHIER
            today_transactions = Transaction.query.filter(
                Transaction.cashier_id == current_user.id,
                Transaction.status == 'completed',
                Transaction.created_at >= today_start_utc,
                Transaction.created_at < tomorrow_start_utc
            ).all()
            
            # CALCULATE STATS
            total_sales = sum(t.total_amount for t in today_transactions)
            total_transactions = len(today_transactions)
            total_items = sum(
                sum(item.quantity for item in t.items)
                for t in today_transactions
            )
            
            # GET RECENT TRANSACTIONS (LAST 5)
            recent_transactions = Transaction.query.filter(
                Transaction.cashier_id == current_user.id,
                Transaction.status == 'completed'
            ).order_by(desc(Transaction.created_at)).limit(5).all()
            
            # FORMAT RECENT TRANSACTIONS dengan waktu lokal
            recent_transactions_data = []
            for t in recent_transactions:
                # Konversi UTC ke waktu lokal Timor Leste
                local_time = t.created_at.replace(tzinfo=pytz.UTC).astimezone(dili_tz)
                
                recent_transactions_data.append({
                    'id': t.id,
                    'transaction_code': t.transaction_code,
                    'total_amount': float(t.total_amount),
                    'items_count': len(t.items),
                    'created_at': local_time.isoformat(),  # Kirim dengan timezone
                    'created_at_local': local_time.strftime('%H:%M'),  # Format jam saja
                })
            
            # Format opened_at dengan timezone lokal
            opened_at_local = None
            if cash_drawer and cash_drawer.opened_at:
                opened_at_local = cash_drawer.opened_at.replace(
                    tzinfo=pytz.UTC
                ).astimezone(dili_tz)
            
            response_data = {
                'success': True,
                'shift_active': shift_active,
                'shift_data': {
                    'id': cash_drawer.id if cash_drawer else None,
                    'drawer_number': cash_drawer.drawer_number if cash_drawer else None,
                    'opening_balance': cash_drawer.opening_balance if cash_drawer else 0,
                    'cash_in': cash_drawer.cash_in if cash_drawer else 0,
                    'opened_at': opened_at_local.isoformat() if opened_at_local else None,
                    'opened_at_time': opened_at_local.strftime('%H:%M') if opened_at_local else None,
                    'duration_minutes': cash_drawer.duration_minutes if cash_drawer else 0
                },
                'stats': {
                    'total_sales': float(total_sales),
                    'total_transactions': total_transactions,
                    'items_sold': total_items,
                    'average_transaction': total_sales / total_transactions if total_transactions > 0 else 0
                },
                'recent_transactions': recent_transactions_data,
                'timezone': 'Asia/Dili'  # Tambahkan info timezone
            }
            
            return jsonify(response_data)
            
        except Exception as e:
            app.logger.error(f'Dashboard summary error: {str(e)}')
            return jsonify({
                'success': False,
                'message': f'Error loading dashboard data: {str(e)}'
            }), 500
    
    @app.route('/api/cashier/inventory/alerts')
    @login_required
    def inventory_alerts():
        """Get low stock alerts"""
        # Products with low stock
        products = Product.query.filter(
            Product.stock <= Product.low_stock_alert,
            Product.stock > 0
        ).all()
        
        # Variants with low stock
        variants = ProductVariant.query.filter(
            ProductVariant.stock <= ProductVariant.alert_at,
            ProductVariant.stock > 0
        ).all()
        
        alerts = []
        
        for product in products:
            status = 'critical' if product.stock <= 5 else 'low'
            alerts.append({
                'product_name': product.name,
                'current_stock': product.stock,
                'low_stock_alert': product.low_stock_alert,
                'status': status
            })
        
        for variant in variants:
            if variant.alert_at:
                status = 'critical' if variant.stock <= 5 else 'low'
                alerts.append({
                    'product_name': f"{variant.product.name} - {variant.name}",
                    'current_stock': variant.stock,
                    'low_stock_alert': variant.alert_at,
                    'status': status
                })
        
        # Mark some as safe for demo
        if not alerts:
            alerts.append({
                'product_name': 'Semua Produk',
                'current_stock': 100,
                'low_stock_alert': 10,
                'status': 'safe'
            })
        
        return jsonify({
            'success': True,
            'alerts': alerts
        })
    
    @app.route('/api/cashier/shift/next-number')
    @login_required
    def shift_next_number():
        """Get next shift number"""
        # Count existing shifts for user
        shift_count = CashDrawer.query.filter_by(
            cashier_id=current_user.id
        ).count()
        
        return jsonify({
            'success': True,
            'next_number': shift_count + 1
        })
    
    @app.route('/api/cashier/shift/summary')
    @login_required
    def shift_summary():
        """Get current shift summary"""
        cash_drawer = get_active_cash_drawer()
        
        if not cash_drawer:
            return jsonify({
                'success': False,
                'message': 'Tidak ada shift aktif'
            }), 400
        
        return jsonify({
            'success': True,
            'opening_balance': cash_drawer.opening_balance,
            'cash_in': cash_drawer.cash_in,
            'cash_out': cash_drawer.cash_out,
            'expected_cash': cash_drawer.opening_balance + cash_drawer.cash_in - cash_drawer.cash_out
        })
    
    @app.route('/cashier/settings')
    @login_required
    def cashier_settings():
        """Cashier Settings"""
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        
        return render_template('cashier/settings.html',
                             user=current_user,
                             current_year=datetime.now().year)
    
    @app.route('/cashier/profile')
    @login_required
    def cashier_profile():
        """Cashier Profile"""
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        
        return render_template('cashier/profile.html',
                             user=current_user,
                             current_year=datetime.now().year)
    
    @app.route('/cashier/online-orders')
    @login_required
    def cashier_online_orders():
        """Online Orders"""
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        
        return render_template('cashier/orders.html',
                             user=current_user,
                             current_year=datetime.now().year)