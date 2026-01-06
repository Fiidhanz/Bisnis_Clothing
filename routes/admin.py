# routes/admin_routes.py
from flask import app, render_template, redirect, url_for, flash, request, jsonify, abort
from flask_login import login_required, current_user
from models import db, User, Product, Category, Supplier, PurchaseOrder, PurchaseOrderItem, Transaction, TransactionItem, StockLog, ProductVariant, CashDrawer, CashDrawerLog, CashDenomination
from functools import wraps
from datetime import datetime, timedelta
import calendar
from sqlalchemy import func, desc, and_, case
import os
import uuid
from werkzeug.utils import secure_filename
import pytz  # <-- TAMBAHKAN UNTUK TIMEZONE


# ========== FUNGSI TIMEZONE TIMOR-LESTE ==========
def get_timorleste_timezone():
    """Return Timor-Leste timezone (Asia/Dili)"""
    return pytz.timezone('Asia/Dili')

def convert_to_timorleste(utc_time):
    """Convert UTC time to Timor-Leste"""
    if utc_time is None:
        return None
    tl_tz = get_timorleste_timezone()
    if utc_time.tzinfo is None:
        # Assume UTC if no timezone
        utc_time = pytz.utc.localize(utc_time)
    return utc_time.astimezone(tl_tz)

def format_timorleste_datetime(dt, format_str='%d/%m/%Y %H:%M:%S'):
    """Format datetime in Timor-Leste"""
    if dt is None:
        return ''
    tl_dt = convert_to_timorleste(dt) if dt.tzinfo else dt
    return tl_dt.strftime(format_str)

def get_current_timorleste_time():
    """Get current time in Timor-Leste"""
    tl_tz = get_timorleste_timezone()
    return datetime.now(tl_tz)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('login'))
        if not current_user.is_admin():
            flash('Akses ditolak! Hanya administrator yang bisa mengakses.', 'danger')
            return redirect(url_for('cashier_dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def allowed_file(filename):
    """Check if the file extension is allowed"""
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def init_admin_routes(app):
    """Initialize admin routes"""

    # ========== API ANALYTICS FILTER (TIMOR-LESTE) ==========
    @app.route('/api/admin/analytics/filter')
    @login_required
    def api_admin_analytics_filter():
        """API untuk filter analytics data (TIMOR-LESTE TIMEZONE)"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            # Setup Timor-Leste timezone
            tl_tz = pytz.timezone('Asia/Dili')
            now_tl = datetime.now(tl_tz)
            
            period = request.args.get('period', 'week')
            start_date_str = request.args.get('start_date')
            end_date_str = request.args.get('end_date')
            
            # Calculate date range based on period (Timor-Leste)
            end_date_tl = now_tl
            
            if period == 'today':
                start_date_tl = end_date_tl.replace(hour=0, minute=0, second=0, microsecond=0)
            elif period == 'week':
                start_date_tl = end_date_tl - timedelta(days=6)
            elif period == 'month':
                start_date_tl = end_date_tl - timedelta(days=29)
            elif period == 'year':
                start_date_tl = datetime(end_date_tl.year, 1, 1, tzinfo=tl_tz)
            elif period == 'custom' and start_date_str and end_date_str:
                try:
                    start_date_tl = datetime.strptime(start_date_str, '%Y-%m-%d')
                    end_date_tl = datetime.strptime(end_date_str, '%Y-%m-%d').replace(hour=23, minute=59, second=59, microsecond=999999)
                    # Convert to Timor-Leste timezone
                    start_date_tl = tl_tz.localize(start_date_tl)
                    end_date_tl = tl_tz.localize(end_date_tl)
                except ValueError:
                    start_date_tl = end_date_tl - timedelta(days=6)
            else:
                start_date_tl = end_date_tl - timedelta(days=6)
            
            # Convert to UTC for database query
            start_date_utc = start_date_tl.astimezone(pytz.utc)
            end_date_utc = end_date_tl.astimezone(pytz.utc)
            
            # Format dates for response
            formatted_start = start_date_tl.strftime('%Y-%m-%d')
            formatted_end = end_date_tl.strftime('%Y-%m-%d')
            
            # ================= GET TRANSACTION DATA =================
            transactions = Transaction.query.filter(
                Transaction.created_at >= start_date_utc.replace(tzinfo=None),
                Transaction.created_at <= end_date_utc.replace(tzinfo=None),
                Transaction.status == 'completed'
            ).all()
            
            total_sales = sum(t.total_amount for t in transactions)
            total_transactions = len(transactions)
            
            # ================= GET CASH DRAWER DATA =================
            cash_in = db.session.query(
                func.coalesce(func.sum(CashDrawer.cash_in), 0)
            ).filter(
                CashDrawer.opened_at >= start_date_utc.replace(tzinfo=None),
                CashDrawer.opened_at <= end_date_utc.replace(tzinfo=None)
            ).scalar() or 0
            
            cash_out = db.session.query(
                func.coalesce(func.sum(CashDrawer.cash_out), 0)
            ).filter(
                CashDrawer.opened_at >= start_date_utc.replace(tzinfo=None),
                CashDrawer.opened_at <= end_date_utc.replace(tzinfo=None)
            ).scalar() or 0
            
            net_cash = cash_in - cash_out
            
            # ================= GET DAILY DATA FOR CHARTS =================
            chart_labels = []
            chart_revenue_data = []
            chart_cash_in_data = []
            chart_cash_out_data = []
            
            # Determine number of days based on period
            if period == 'today':
                days = 1
                labels = ['00:00', '04:00', '08:00', '12:00', '16:00', '20:00', '24:00']
            elif period == 'week':
                days = 7
                labels = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sab', 'Dom']
            elif period == 'month':
                days = 30
                labels = [f'Dia {i+1}' for i in range(30)]
            elif period == 'year':
                days = 12
                labels = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 
                        'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
            else:
                days = 7
                labels = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sab', 'Dom']
            
            # For daily/weekly data
            if period in ['today', 'week', 'custom']:
                daily_data = {}
                for i in range(days):
                    date = end_date_tl - timedelta(days=(days-1-i))
                    date_str = date.strftime('%Y-%m-%d')
                    daily_data[date_str] = {
                        'revenue': 0,
                        'cash_in': 0,
                        'cash_out': 0
                    }
                
                # Aggregate transaction data
                for t in transactions:
                    # Convert transaction time to Timor-Leste for grouping
                    if t.created_at:
                        tx_time_tl = pytz.utc.localize(t.created_at).astimezone(tl_tz)
                        date_str = tx_time_tl.strftime('%Y-%m-%d')
                        if date_str in daily_data:
                            daily_data[date_str]['revenue'] += t.total_amount
                
                # Aggregate cash drawer data
                cash_drawers = CashDrawer.query.filter(
                    CashDrawer.opened_at >= start_date_utc.replace(tzinfo=None),
                    CashDrawer.opened_at <= end_date_utc.replace(tzinfo=None)
                ).all()
                
                for drawer in cash_drawers:
                    if drawer.opened_at:
                        opened_tl = pytz.utc.localize(drawer.opened_at).astimezone(tl_tz)
                        date_str = opened_tl.strftime('%Y-%m-%d')
                        if date_str in daily_data:
                            daily_data[date_str]['cash_in'] += drawer.cash_in or 0
                            daily_data[date_str]['cash_out'] += drawer.cash_out or 0
                
                # Prepare chart data
                chart_labels = labels[:days]
                for i in range(days):
                    date = end_date_tl - timedelta(days=(days-1-i))
                    date_str = date.strftime('%Y-%m-%d')
                    day_data = daily_data.get(date_str, {'revenue': 0, 'cash_in': 0, 'cash_out': 0})
                    chart_revenue_data.append(day_data['revenue'])
                    chart_cash_in_data.append(day_data['cash_in'])
                    chart_cash_out_data.append(day_data['cash_out'])
            
            # For monthly/yearly data
            else:
                # Simplified data for now
                chart_labels = labels
                chart_revenue_data = [total_sales / days] * days if days > 0 else [0]
                chart_cash_in_data = [cash_in / days] * days if days > 0 else [0]
                chart_cash_out_data = [cash_out / days] * days if days > 0 else [0]
            
            # ================= GET CASHIER PERFORMANCE =================
            cashier_stats = db.session.query(
                User.username,
                func.count(Transaction.id).label('total_transactions'),
                func.sum(Transaction.total_amount).label('total_sales')
            ).join(
                Transaction, Transaction.cashier_id == User.id
            ).filter(
                Transaction.created_at >= start_date_utc.replace(tzinfo=None),
                Transaction.created_at <= end_date_utc.replace(tzinfo=None),
                Transaction.status == 'completed'
            ).group_by(User.username).order_by(
                func.sum(Transaction.total_amount).desc()
            ).limit(5).all()
            
            formatted_cashiers = []
            for username, total_trx, total_sales_cashier in cashier_stats:
                formatted_cashiers.append({
                    'username': username,
                    'total_transactions': int(total_trx),
                    'total_sales': float(total_sales_cashier or 0)
                })
            
            # ================= GET RECENT CASH DRAWERS =================
            recent_drawers_data = CashDrawer.query.filter(
                CashDrawer.opened_at >= start_date_utc.replace(tzinfo=None),
                CashDrawer.opened_at <= end_date_utc.replace(tzinfo=None)
            ).order_by(CashDrawer.opened_at.desc()).limit(10).all()
            
            recent_drawers = []
            for drawer in recent_drawers_data:
                # Convert timestamps to Timor-Leste for display
                opened_at_tl = None
                if drawer.opened_at:
                    opened_at_tl = pytz.utc.localize(drawer.opened_at).astimezone(tl_tz)
                
                recent_drawers.append({
                    'id': drawer.id,
                    'drawer_number': drawer.drawer_number,
                    'cashier_username': drawer.cashier.username if drawer.cashier else 'Unknown',
                    'status': drawer.status,
                    'opening_balance': float(drawer.opening_balance or 0),
                    'actual_cash': float(drawer.actual_cash or 0),
                    'difference': float(drawer.difference or 0),
                    'opened_at': opened_at_tl.strftime('%Y-%m-%d %H:%M') if opened_at_tl else None
                })
            
            # ================= CALCULATE PERCENTAGE CHANGES =================
            # Get previous period data for comparison
            if period == 'today':
                prev_start_date = start_date_tl - timedelta(days=1)
                prev_end_date = end_date_tl - timedelta(days=1)
            elif period == 'week':
                prev_start_date = start_date_tl - timedelta(days=7)
                prev_end_date = end_date_tl - timedelta(days=7)
            elif period == 'month':
                prev_start_date = start_date_tl - timedelta(days=30)
                prev_end_date = end_date_tl - timedelta(days=30)
            elif period == 'year':
                prev_start_date = datetime(start_date_tl.year - 1, 1, 1, tzinfo=tl_tz)
                prev_end_date = datetime(start_date_tl.year - 1, 12, 31, 23, 59, 59, tzinfo=tl_tz)
            else:
                prev_start_date = start_date_tl - timedelta(days=7)
                prev_end_date = end_date_tl - timedelta(days=7)
            
            # Convert previous period to UTC
            prev_start_utc = prev_start_date.astimezone(pytz.utc)
            prev_end_utc = prev_end_date.astimezone(pytz.utc)
            
            # Get previous period data
            prev_transactions = Transaction.query.filter(
                Transaction.created_at >= prev_start_utc.replace(tzinfo=None),
                Transaction.created_at <= prev_end_utc.replace(tzinfo=None),
                Transaction.status == 'completed'
            ).all()
            
            prev_total_sales = sum(t.total_amount for t in prev_transactions)
            prev_total_transactions = len(prev_transactions)
            
            # Calculate percentage changes
            revenue_change = 0
            transactions_change = 0
            
            if prev_total_sales > 0:
                revenue_change = ((total_sales - prev_total_sales) / prev_total_sales) * 100
            
            if prev_total_transactions > 0:
                transactions_change = ((total_transactions - prev_total_transactions) / prev_total_transactions) * 100
            
            avg_transaction_change = revenue_change  # Simplified
            
            return jsonify({
                'success': True,
                'period': period,
                'date_range': {
                    'start_date': formatted_start,
                    'end_date': formatted_end,
                    'timezone': 'Asia/Dili (Timor-Leste)'
                },
                'stats': {
                    'revenue': float(total_sales),
                    'transactions': total_transactions,
                   'avg_transaction': float(total_sales / total_transactions) if total_transactions > 0 else 0,
                    'net_cash': float(net_cash),
                    'cash_in': float(cash_in),
                    'cash_out': float(cash_out),
                    'revenue_change': float(revenue_change),
                    'transactions_change': float(transactions_change),
                    'avg_transaction_change': float(avg_transaction_change)
                },
                'charts': {
                    'labels': chart_labels,
                    'revenue': chart_revenue_data,
                    'cash_in': chart_cash_in_data,
                    'cash_out': chart_cash_out_data
                },
                'tables': {
                    'cashier_stats': formatted_cashiers,
                    'recent_drawers': recent_drawers
                }
            })
            
        except Exception as e:
            app.logger.error(f'Error in analytics filter API: {str(e)}')
            return jsonify({
                'success': False,
                'message': f'Terjadi kesalahan: {str(e)}'
            }), 500
    
    # ========== API DASHBOARD FILTER (TIMOR-LESTE) ==========
    @app.route('/api/admin/dashboard/filter')
    @login_required
    def api_admin_dashboard_filter():
        """API untuk filter dashboard data dengan perhitungan REAL dari database (TIMOR-LESTE TIMEZONE)"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            # ========== SETUP TIMOR-LESTE TIMEZONE ==========
            tl_tz = pytz.timezone('Asia/Dili')
            
            # Waktu sekarang di Timor-Leste
            now_tl = datetime.now(tl_tz)
            
            app.logger.info("=" * 60)
            app.logger.info("📊 DASHBOARD API - DATA REAL DARI TRANSACTIONS (TIMOR-LESTE)")
            app.logger.info(f"🕐 Waktu Sekarang (Timor-Leste): {now_tl.strftime('%d/%m/%Y %H:%M:%S')}")
            app.logger.info(f"📍 User: {current_user.username}")
            app.logger.info("=" * 60)
            
            period = request.args.get('period', 'week')
            start_date_str = request.args.get('start_date')
            end_date_str = request.args.get('end_date')
            
            # ========== TENTUKAN RANGE TANGGAL BERDASARKAN PERIODE ==========
            if period == 'today':
                # HARI INI di Timor-Leste
                start_date_tl = now_tl.replace(hour=0, minute=0, second=0, microsecond=0)
                end_date_tl = now_tl.replace(hour=23, minute=59, second=59, microsecond=999999)
                
            elif period == 'week':
                # 7 HARI TERAKHIR (termasuk hari ini)
                start_date_tl = now_tl - timedelta(days=6)
                start_date_tl = start_date_tl.replace(hour=0, minute=0, second=0, microsecond=0)
                end_date_tl = now_tl.replace(hour=23, minute=59, second=59, microsecond=999999)
                
            elif period == 'month':
                # 30 HARI TERAKHIR
                start_date_tl = now_tl - timedelta(days=29)
                start_date_tl = start_date_tl.replace(hour=0, minute=0, second=0, microsecond=0)
                end_date_tl = now_tl.replace(hour=23, minute=59, second=59, microsecond=999999)
                
            elif period == 'year':
                # TAHUN INI
                start_date_tl = datetime(now_tl.year, 1, 1, tzinfo=tl_tz)
                end_date_tl = now_tl.replace(hour=23, minute=59, second=59, microsecond=999999)
                
            elif period == 'custom' and start_date_str and end_date_str:
                # CUSTOM DATE RANGE
                try:
                    start_date_tl = datetime.strptime(start_date_str, '%Y-%m-%d')
                    end_date_tl = datetime.strptime(end_date_str, '%Y-%m-%d')
                    # Convert to Timor-Leste timezone
                    start_date_tl = tl_tz.localize(start_date_tl.replace(hour=0, minute=0, second=0, microsecond=0))
                    end_date_tl = tl_tz.localize(end_date_tl.replace(hour=23, minute=59, second=59, microsecond=999999))
                except ValueError:
                    # Default to last 7 days
                    start_date_tl = now_tl - timedelta(days=6)
                    start_date_tl = start_date_tl.replace(hour=0, minute=0, second=0, microsecond=0)
                    end_date_tl = now_tl.replace(hour=23, minute=59, second=59, microsecond=999999)
            else:
                # DEFAULT: last 7 days
                start_date_tl = now_tl - timedelta(days=6)
                start_date_tl = start_date_tl.replace(hour=0, minute=0, second=0, microsecond=0)
                end_date_tl = now_tl.replace(hour=23, minute=59, second=59, microsecond=999999)
            
            app.logger.info(f"📅 Date Range (Timor-Leste): {start_date_tl.strftime('%d/%m/%Y %H:%M:%S')} to {end_date_tl.strftime('%d/%m/%Y %H:%M:%S')}")
            
            # ========== QUERY DATA REAL DARI DATABASE ==========
            # Convert to UTC untuk query database
            start_date_utc = start_date_tl.astimezone(pytz.utc)
            end_date_utc = end_date_tl.astimezone(pytz.utc)
            
            # Convert to naive datetime untuk query database
            start_date_naive = start_date_utc.replace(tzinfo=None)
            end_date_naive = end_date_utc.replace(tzinfo=None)
            
            # DEBUG: Tampilkan query parameter
            app.logger.info(f"🔍 Query Parameters (UTC):")
            app.logger.info(f"   Start: {start_date_naive}")
            app.logger.info(f"   End: {end_date_naive}")
            
            # 1. HITUNG PENDAPATAN REAL - QUERY TERPISAH
            revenue_query = db.session.query(
                func.coalesce(func.sum(Transaction.total_amount), 0.0)
            ).filter(
                Transaction.created_at.between(start_date_naive, end_date_naive),
                Transaction.status == 'completed'
            )
            
            total_revenue = revenue_query.scalar() or 0.0
            app.logger.info(f"💰 Revenue Query Result: {total_revenue}")
            
            # 2. HITUNG JUMLAH TRANSAKSI REAL - QUERY TERPISAH
            transactions_count = db.session.query(
                func.count(Transaction.id)
            ).filter(
                Transaction.created_at.between(start_date_naive, end_date_naive),
                Transaction.status == 'completed'
            ).scalar() or 0
            
            app.logger.info(f"🛒 Transactions Count: {transactions_count}")
            
            # 3. HITUNG BIAYA PURCHASE ORDER REAL - QUERY TERPISAH
            total_purchase_cost = 0.0
            try:
                total_purchase_cost = db.session.query(
                    func.coalesce(func.sum(PurchaseOrder.total_amount), 0.0)
                ).filter(
                    PurchaseOrder.created_at.between(start_date_naive, end_date_naive),
                    PurchaseOrder.status.in_(['approved', 'fulfilled'])
                ).scalar() or 0.0
                app.logger.info(f"📦 Purchase Cost: {total_purchase_cost}")
            except Exception as e:
                app.logger.warning(f"⚠️ Tidak ada data purchase order: {str(e)}")
                total_purchase_cost = 0.0
            
            # 4. HITUNG KEUNTUNGAN REAL
            total_profit = total_revenue - total_purchase_cost
            app.logger.info(f"📈 Total Profit: {total_profit}")
            
            # 5. HITUNG PRODUK TERLARIS - QUERY TERPISAH
            top_products = []
            try:
                # DEBUG: Cek apakah ada transaction items
                total_items = db.session.query(func.count(TransactionItem.id)).scalar() or 0
                app.logger.info(f"🔍 Total Transaction Items di database: {total_items}")
                
                if total_items > 0:
                    # PERTAMA: Coba query dengan ProductVariant
                    try:
                        top_products_query = db.session.query(
                            Product.name,
                            ProductVariant.sku,
                            func.coalesce(ProductCategory.name, 'Umum').label('category_name'),
                            func.coalesce(func.sum(TransactionItem.quantity), 0).label('total_sold'),
                            func.coalesce(func.sum(TransactionItem.subtotal), 0).label('total_revenue'),
                            func.coalesce(Product.stock, 0).label('stock')
                        ).join(
                            TransactionItem, Product.id == TransactionItem.product_id
                        ).join(
                            Transaction, TransactionItem.transaction_id == Transaction.id
                        ).outerjoin(
                            ProductVariant, TransactionItem.variant_id == ProductVariant.id
                        ).outerjoin(
                            ProductCategory, Product.category_id == ProductCategory.id
                        ).filter(
                            Transaction.status == 'completed',
                            Transaction.created_at.between(start_date_naive, end_date_naive)
                        ).group_by(
                            Product.id, Product.name, ProductVariant.sku, ProductCategory.name, Product.stock
                        ).having(
                            func.coalesce(func.sum(TransactionItem.quantity), 0) > 0
                        ).order_by(
                            func.coalesce(func.sum(TransactionItem.quantity), 0).desc()
                        ).limit(10).all()
                        
                        app.logger.info(f"✅ Query produk terlaris dengan variant: {len(top_products_query)} hasil")
                        
                    except Exception as e:
                        app.logger.warning(f"⚠️ Query dengan ProductVariant error: {str(e)}")
                        # JIKA GAGAL, coba query tanpa ProductVariant
                        app.logger.info("🔄 Mencoba query tanpa ProductVariant...")
                        top_products_query = db.session.query(
                            Product.name,
                            func.coalesce(ProductCategory.name, 'Umum').label('category_name'),
                            func.coalesce(func.sum(TransactionItem.quantity), 0).label('total_sold'),
                            func.coalesce(func.sum(TransactionItem.subtotal), 0).label('total_revenue'),
                            func.coalesce(Product.stock, 0).label('stock')
                        ).join(
                            TransactionItem, Product.id == TransactionItem.product_id
                        ).join(
                            Transaction, TransactionItem.transaction_id == Transaction.id
                        ).outerjoin(
                            ProductCategory, Product.category_id == ProductCategory.id
                        ).filter(
                            Transaction.status == 'completed',
                            Transaction.created_at.between(start_date_naive, end_date_naive)
                        ).group_by(
                            Product.id, Product.name, ProductCategory.name, Product.stock
                        ).having(
                            func.coalesce(func.sum(TransactionItem.quantity), 0) > 0
                        ).order_by(
                            func.coalesce(func.sum(TransactionItem.quantity), 0).desc()
                        ).limit(10).all()
                        
                        app.logger.info(f"✅ Query produk terlaris tanpa variant: {len(top_products_query)} hasil")
                    
                    # Proses hasil query
                    if top_products_query and len(top_products_query) > 0:
                        for product in top_products_query:
                            # Cek apakah ada atribut sku dalam hasil query
                            sku_value = '-'
                            if hasattr(product, 'sku') and product.sku:
                                sku_value = product.sku
                            
                            top_products.append({
                                'name': product.name,
                                'sku': sku_value,
                                'category': getattr(product, 'category_name', 'Umum') or 'Umum',
                                'total_sold': int(product.total_sold) if product.total_sold else 0,
                                'total_revenue': float(product.total_revenue) if product.total_revenue else 0,
                                'stock': int(product.stock) if product.stock else 0
                            })
                            
                            app.logger.info(f"   📦 {product.name}: {product.total_sold} terjual, Rp {product.total_revenue:,.0f}")
                    else:
                        app.logger.warning("⚠️ Query tidak mengembalikan hasil (mungkin tidak ada transaksi)")
                
                else:
                    app.logger.warning("⚠️ Tidak ada transaction items di database")
                    
            except Exception as e:
                app.logger.error(f"❌ Error getting top products: {str(e)}", exc_info=True)
                
                # FALLBACK: Query paling sederhana
                try:
                    app.logger.info("🔄 Mencoba fallback query sederhana...")
                    
                    # Cari dari transaksi langsung
                    alternative_query = db.session.query(
                        TransactionItem.product_id,
                        func.sum(TransactionItem.quantity).label('total_sold'),
                        func.sum(TransactionItem.subtotal).label('total_revenue')
                    ).join(
                        Transaction, Transaction.id == TransactionItem.transaction_id
                    ).filter(
                        Transaction.status == 'completed',
                        Transaction.created_at.between(start_date_naive, end_date_naive)
                    ).group_by(TransactionItem.product_id).order_by(
                        func.sum(TransactionItem.quantity).desc()
                    ).limit(5).all()
                    
                    app.logger.info(f"Fallback query hasil: {len(alternative_query)} items")
                    
                    for item in alternative_query:
                        product = Product.query.get(item.product_id)
                        if product:
                            top_products.append({
                                'name': product.name,
                                'sku': '-',  # Placeholder karena tidak ada SKU
                                'category': product.category.name if product.category else 'Umum',
                                'total_sold': int(item.total_sold) if item.total_sold else 0,
                                'total_revenue': float(item.total_revenue) if item.total_revenue else 0,
                                'stock': product.stock or 0
                            })
                            
                            app.logger.info(f"   ✅ {product.name}: {item.total_sold} terjual")
                except Exception as e2:
                    app.logger.error(f"❌ Fallback query juga error: {str(e2)}")

            app.logger.info(f"🏆 TOP PRODUCTS TO SEND: {len(top_products)} items")
            
            # 6. HITUNG DATA UNTUK CHART (7 HARI TERAKHIR SAJA) - QUERY TERPISAH
            chart_labels = []
            chart_revenue_data = []
            chart_profit_data = []
            chart_purchase_cost_data = []
            
            try:
                # Untuk chart, selalu tampilkan 7 hari terakhir di Timor-Leste
                for i in range(7):
                    day_date = now_tl - timedelta(days=(6 - i))
                    day_start = day_date.replace(hour=0, minute=0, second=0, microsecond=0)
                    day_end = day_date.replace(hour=23, minute=59, second=59, microsecond=999999)
                    
                    # Convert to UTC untuk query
                    day_start_utc = day_start.astimezone(pytz.utc)
                    day_end_utc = day_end.astimezone(pytz.utc)
                    day_start_naive = day_start_utc.replace(tzinfo=None)
                    day_end_naive = day_end_utc.replace(tzinfo=None)
                    
                    # Label hari
                    day_names = ['Domingo', 'Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado']
                    chart_labels.append(f"{day_names[day_date.weekday()]}\n{day_date.strftime('%d/%m')}")
                    
                    # Revenue hari ini - QUERY TERPISAH
                    day_revenue = db.session.query(
                        func.coalesce(func.sum(Transaction.total_amount), 0.0)
                    ).filter(
                        Transaction.created_at.between(day_start_naive, day_end_naive),
                        Transaction.status == 'completed'
                    ).scalar() or 0.0
                    
                    # Purchase cost hari ini - QUERY TERPISAH
                    day_cost = db.session.query(
                        func.coalesce(func.sum(PurchaseOrder.total_amount), 0.0)
                    ).filter(
                        PurchaseOrder.created_at.between(day_start_naive, day_end_naive),
                        PurchaseOrder.status.in_(['approved', 'fulfilled'])
                    ).scalar() or 0.0
                    
                    chart_revenue_data.append(float(day_revenue))
                    chart_purchase_cost_data.append(float(day_cost))
                    chart_profit_data.append(float(day_revenue - day_cost))
                    
                    app.logger.info(f"📊 Chart Day {day_date.strftime('%d/%m')} Timor-Leste: Revenue={day_revenue}, Cost={day_cost}")
                    
            except Exception as e:
                app.logger.error(f"❌ Error generating chart data: {str(e)}")
                # Fallback data
                chart_labels = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sab', 'Dom']
                chart_revenue_data = [0, 0, 0, 0, 0, 0, 0]
                chart_purchase_cost_data = [0, 0, 0, 0, 0, 0, 0]
                chart_profit_data = [0, 0, 0, 0, 0, 0, 0]
            
            # 7. DATA TABEL LAINNYA - QUERY TERPISAH
            recent_transactions = []
            low_stock_products = []
            
            try:
                # Recent transactions (5 terbaru dari periode ini) - QUERY TERPISAH
                recent_tx_query = db.session.query(Transaction).filter(
                    Transaction.created_at.between(start_date_naive, end_date_naive),
                    Transaction.status == 'completed'
                ).order_by(Transaction.created_at.desc()).limit(5).all()
                
                for tx in recent_tx_query:
                    # Convert to Timor-Leste for display
                    tx_time_tl = None
                    if tx.created_at:
                        tx_time_tl = pytz.utc.localize(tx.created_at).astimezone(tl_tz)
                    
                    recent_transactions.append({
                        'transaction_code': tx.transaction_code,
                        'created_at': tx_time_tl.isoformat() if tx_time_tl else None,
                        'created_at_tl': tx_time_tl.strftime('%d/%m/%Y %H:%M') if tx_time_tl else None,
                        'total_amount': float(tx.total_amount) if tx.total_amount else 0,
                        'status': tx.status
                    })
                
                # Low stock products (dari semua produk) - QUERY TERPISAH
                low_stock = db.session.query(Product).filter(
                    Product.stock <= Product.low_stock_alert,
                    Product.stock > 0
                ).order_by(Product.stock.asc()).limit(5).all()
                
                for product in low_stock:
                    low_stock_products.append({
                        'name': product.name,
                        'category': product.category.name if product.category else 'Umum',
                        'stock': product.stock,
                        'low_stock_alert': product.low_stock_alert or 10
                    })
                    
            except Exception as e:
                app.logger.error(f"❌ Error getting table data: {str(e)}")
            
            # ========== BUILD RESPONSE ==========
            response_data = {
                'success': True,
                'stats': {
                    'revenue': float(total_revenue),
                    'purchase_cost': float(total_purchase_cost),
                    'profit': float(total_profit),
                    'transactions': int(transactions_count),
                    'revenue_change': 0.0,
                    'purchase_cost_change': 0.0,
                    'profit_change': 0.0,
                    'transactions_change': 0.0
                },
                'charts': {
                    'labels': chart_labels,
                    'revenue': chart_revenue_data,
                    'purchase_cost': chart_purchase_cost_data,
                    'profit': chart_profit_data
                },
                'tables': {
                    'recent_transactions': recent_transactions,
                    'top_products': top_products,
                    'low_stock': low_stock_products
                },
                'period_info': {
                    'period': period,
                    'start_date': start_date_tl.strftime('%Y-%m-%d'),
                    'end_date': end_date_tl.strftime('%Y-%m-%d'),
                    'timezone': 'Asia/Dili (Timor-Leste)',
                    'current_tl_time': now_tl.strftime('%d/%m/%Y %H:%M:%S'),
                    'debug': {
                        'query_start_utc': start_date_naive.strftime('%Y-%m-%d %H:%M:%S'),
                        'query_end_utc': end_date_naive.strftime('%Y-%m-%d %H:%M:%S'),
                        'transactions_found': transactions_count,
                        'revenue_found': total_revenue,
                        'top_products_count': len(top_products)
                    }
                }
            }
            
            app.logger.info("=" * 60)
            app.logger.info("📤 RESPONSE AKAN DIKIRIM (TIMOR-LESTE):")
            app.logger.info(f"💰 Revenue: Rp {total_revenue:,.0f}")
            app.logger.info(f"🛒 Transactions: {transactions_count}")
            app.logger.info(f"📦 Purchase Cost: Rp {total_purchase_cost:,.0f}")
            app.logger.info(f"📈 Profit: Rp {total_profit:,.0f}")
            app.logger.info(f"🏆 Top Products: {len(top_products)} items")
            app.logger.info(f"📅 Period: {period} ({start_date_tl.strftime('%d/%m/%Y')} - {end_date_tl.strftime('%d/%m/%Y')})")
            app.logger.info("=" * 60)
            
            return jsonify(response_data)
            
        except Exception as e:
            app.logger.error(f'❌ ERROR CRITICAL in dashboard API: {str(e)}', exc_info=True)
            return jsonify({
                'success': False,
                'message': f'Terjadi kesalahan: {str(e)}',
                'debug_info': 'Cek log Flask untuk detail error'
            }), 500
    
    # ========== ADMIN DASHBOARD ==========
    @app.route('/admin/dashboard')
    @login_required
    def admin_dashboard():
        """Admin Dashboard dengan data lengkap untuk chart (TIMOR-LESTE TIMEZONE)"""
        if not current_user.is_admin():
            flash('Akses ditolak! Hanya administrator yang bisa mengakses.', 'danger')
            return redirect(url_for('cashier_dashboard'))
        
        # Setup Timor-Leste timezone
        tl_tz = pytz.timezone('Asia/Dili')
        now_tl = datetime.now(tl_tz)
        
        # Data statistik dasar
        total_products = Product.query.count()
        total_categories = Category.query.count()
        
        # Hitung total stock dari semua variants
        total_stock = db.session.query(db.func.sum(ProductVariant.stock)).scalar() or 0
        
        # Data untuk 7 hari terakhir (untuk filter default) - Timor-Leste
        end_date_tl = now_tl
        start_date_tl = end_date_tl - timedelta(days=6)
        
        # Produk terbaru (dengan variants)
        recent_products = Product.query \
            .options(db.joinedload(Product.variants)) \
            .order_by(Product.created_at.desc()).limit(5).all()
        
        # Data untuk stok hampir habis (kurang dari 10)
        low_stock_products = db.session.query(
            Product,
            func.sum(ProductVariant.stock).label('total_stock')
        ).join(ProductVariant).group_by(Product.id) \
        .having(func.sum(ProductVariant.stock) < 10) \
        .order_by(func.sum(ProductVariant.stock)).limit(5).all()
        
        low_stock_list = []
        for product, total_stock in low_stock_products:
            low_stock_list.append({
                'id': product.id,
                'name': product.name,
                'stock': total_stock,
                'category': product.category.name if product.category else 'Umum'
            })
        
        return render_template('admin/dashboard.html', 
                            user=current_user,
                            total_products=total_products,
                            total_categories=total_categories,
                            total_stock=total_stock,
                            recent_products=recent_products,
                            low_stock_products=low_stock_list,
                            
                            # Tanggal untuk filter default (Timor-Leste)
                            start_date=start_date_tl.strftime('%Y-%m-%d'),
                            end_date=end_date_tl.strftime('%Y-%m-%d'),
                            
                            # Timezone info
                            timezone='Timor-Leste (Asia/Dili)',
                            current_time=now_tl.strftime('%d/%m/%Y %H:%M:%S'))
    
        
            # ========== API CATEGORY DETAILS ==========
        # ========== API CATEGORY DETAILS ==========
    @app.route('/admin/api/category/<int:category_id>/details')
    @login_required
    def api_category_details(category_id):

        """API untuk mendapatkan detail category dengan produk dan variant"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            category = Category.query.get_or_404(category_id)
            
            # Get products in this category with variants
            products = Product.query.filter_by(category_id=category_id)\
                .options(db.joinedload(Product.variants)).all()
            
            products_data = []
            total_stock = 0
            
            for product in products:
                # Hitung total stock dari product dan variants
                product_stock = product.stock or 0
                variant_stock = 0
                
                if product.variants:
                    variant_stock = sum(variant.stock or 0 for variant in product.variants)
                
                total_product_stock = product_stock + variant_stock
                total_stock += total_product_stock
                
                products_data.append({
                    'id': product.id,
                    'name': product.name,
                    'brand': product.brand or 'No brand',
                    'status': product.status,
                    'variants_count': len(product.variants) if product.variants else 0,
                    'total_stock': total_product_stock
                })
            
            return jsonify({
                'success': True,
                'category': {
                    'id': category.id,
                    'name': category.name,
                    'description': category.description or 'No description',
                    'created_at': category.created_at.isoformat() if category.created_at else None
                },
                'products': products_data,
                'products_count': len(products),
                'total_stock': total_stock
            })
            
        except Exception as e:
            app.logger.error(f'Error loading category details: {str(e)}')
            return jsonify({
                'success': False,
                'message': f'Error loading category details: {str(e)}'
            }), 500

    @app.route('/admin/api/category/<int:category_id>/assign-products')
    @login_required
    def api_category_assign_products(category_id):

        """API untuk mendapatkan produk yang bisa di-assign ke category"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            # Get products that are not in this category or uncategorized
            products = Product.query.filter(
                db.or_(
                    Product.category_id.is_(None),
                    Product.category_id != category_id
                )
            ).options(db.joinedload(Product.category)).order_by(Product.name).all()
            
            products_data = []
            for product in products:
                product_stock = product.stock or 0
                variant_stock = 0
                
                if product.variants:
                    variant_stock = sum(variant.stock or 0 for variant in product.variants)
                
                products_data.append({
                    'id': product.id,
                    'name': product.name,
                    'brand': product.brand or 'No brand',
                    'category_name': product.category.name if product.category else 'Uncategorized',
                    'variants_count': len(product.variants) if product.variants else 0,
                    'total_stock': product_stock + variant_stock
                })
            
            return jsonify({
                'success': True,
                'products': products_data
            })
            
        except Exception as e:
            app.logger.error(f'Error loading assign products: {str(e)}')
            return jsonify({
                'success': False,
                'message': f'Error loading products: {str(e)}'
            }), 500
        
        
            
            # routes/admin.py - Perbaikan indentasi
    # ========== API EDIT PRODUCT (LENGKAP) ==========
    @app.route('/api/product/edit/<int:product_id>', methods=['GET', 'POST'])
    @login_required
    def api_edit_product(product_id):
        """API untuk edit produk dengan handling lengkap"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            if request.method == 'GET':
                # GET request: Ambil data produk untuk form edit
                product = Product.query.options(
                    db.joinedload(Product.category),
                    db.joinedload(Product.variants)
                ).get(product_id)
                
                if not product:
                    return jsonify({'success': False, 'message': 'Product not found'}), 404
                
                # Prepare product data
                product_data = {
                    'id': product.id,
                    'name': product.name,
                    'description': product.description or '',
                    'brand': product.brand or '',
                    'status': product.status,
                    'tax_rate': float(product.tax_rate) if product.tax_rate else 0,
                    'requires_prescription': bool(product.requires_prescription),
                    'has_expiry_date': bool(product.has_expiry_date),
                    'track_inventory': bool(product.track_inventory),
                    'track_cogs': bool(product.track_cogs),
                    'stock': product.stock,
                    'low_stock_alert': product.low_stock_alert or 10,
                    'image': product.image or '',
                    'category_id': product.category_id if product.category else None,
                    'price': float(product.price) if product.price else 0,
                    'variants': []
                }
                
                # Add variants
                if product.variants:
                    for variant in product.variants:
                        variant_data = {
                            'id': variant.id,
                            'name': variant.name or '',
                            'price': float(variant.price) if variant.price else 0,
                            'stock': variant.stock,
                            'sku': variant.sku or '',
                            'barcode': variant.barcode or '',
                            'weight': variant.weight,
                            'dimensions': variant.dimensions or '',
                            'alert_at': variant.alert_at or 5
                        }
                        product_data['variants'].append(variant_data)
                
                return jsonify({
                    'success': True,
                    'product': product_data
                })
            
            elif request.method == 'POST':
                # POST request: Update produk
                product = Product.query.get_or_404(product_id)
                
                # Get current time in Timor-Leste, then convert to UTC for storage
                tl_tz = pytz.timezone('Asia/Dili')
                now_tl = datetime.now(tl_tz)
                now_utc = now_tl.astimezone(pytz.utc)
                
                # === 1. UPDATE BASIC PRODUCT INFO ===
                product.name = request.form.get('product_name', product.name)
                product.description = request.form.get('description', product.description)
                product.brand = request.form.get('brand', product.brand)
                product.status = request.form.get('status', product.status)
                
                # Handle tax rate
                try:
                    tax_rate = request.form.get('tax_rate')
                    if tax_rate:
                        product.tax_rate = float(tax_rate)
                except:
                    product.tax_rate = product.tax_rate
                
                # Handle base price
                try:
                    price = request.form.get('price')
                    if price:
                        product.price = float(price)
                except:
                    product.price = product.price
                
                # === 2. UPDATE BOOLEAN FIELDS ===
                product.requires_prescription = 'requires_prescription' in request.form
                product.has_expiry_date = 'has_expiry_date' in request.form
                
                # Handle track_inventory dengan benar
                track_inventory = 'track_inventory' in request.form
                product.track_inventory = track_inventory
                
                product.track_cogs = 'track_cogs' in request.form
                
                # === 3. UPDATE INVENTORY SETTINGS ===
                if track_inventory:
                    try:
                        new_stock = int(request.form.get('stock', product.stock or 0))
                        old_stock = product.stock or 0
                        
                        if old_stock != new_stock:
                            # Log stock change
                            stock_log = StockLog(
                                product_id=product.id,
                                product_name=f"{product.name} (Main)",
                                type='adjust',
                                amount=new_stock - old_stock,
                                reason='manual_update',
                                previous_stock=old_stock,
                                new_stock=new_stock,
                                created_by=current_user.id,
                                created_at=now_utc.replace(tzinfo=None)
                            )
                            db.session.add(stock_log)
                        
                        product.stock = new_stock
                    except:
                        # Jika gagal parse, set ke 0
                        product.stock = 0
                    
                    try:
                        low_stock_alert = request.form.get('low_stock_alert')
                        if low_stock_alert:
                            product.low_stock_alert = int(low_stock_alert)
                        else:
                            product.low_stock_alert = 10  # Default value
                    except:
                        product.low_stock_alert = 10
                else:
                    # Jika track_inventory false, set stock ke 0 (bukan None)
                    product.stock = 0
                    product.low_stock_alert = None
                
                # === 4. UPDATE CATEGORY ===
                category_id = request.form.get('category_id')
                if category_id and category_id != 'null' and category_id != '':
                    try:
                        product.category_id = int(category_id)
                    except:
                        product.category_id = None
                else:
                    product.category_id = None
                
                # === 5. UPDATE IMAGE ===
                remove_image = request.form.get('remove_image') == '1'
                
                if remove_image and product.image:
                    # Delete old image file
                    old_image_path = os.path.join(app.config['UPLOAD_FOLDER'], product.image)
                    if os.path.exists(old_image_path):
                        os.remove(old_image_path)
                    product.image = None
                
                if 'product_image' in request.files:
                    file = request.files['product_image']
                    if file and file.filename != '':
                        if allowed_file(file.filename):
                            # Delete old image if exists
                            if product.image:
                                old_image_path = os.path.join(app.config['UPLOAD_FOLDER'], product.image)
                                if os.path.exists(old_image_path):
                                    os.remove(old_image_path)
                            
                            # Save new image
                            filename = secure_filename(file.filename)
                            unique_filename = f"{uuid.uuid4().hex}_{filename}"
                            upload_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'products')
                            os.makedirs(upload_dir, exist_ok=True)
                            file_path = os.path.join(upload_dir, unique_filename)
                            file.save(file_path)
                            product.image = f"products/{unique_filename}"
                
                # === 6. UPDATE VARIANTS ===
                variant_ids = request.form.getlist('variant_ids[]')
                variant_names = request.form.getlist('variant_names[]')
                variant_prices = request.form.getlist('variant_prices[]')
                variant_stocks = request.form.getlist('variant_stocks[]')
                variant_skus = request.form.getlist('variant_skus[]')
                variant_barcodes = request.form.getlist('variant_barcodes[]')
                variant_weights = request.form.getlist('variant_weights[]')
                variant_dimensions = request.form.getlist('variant_dimensions[]')
                
                # Track existing variant IDs
                existing_variant_ids = {str(v.id) for v in product.variants}
                updated_variant_ids = set()
                
                for i in range(len(variant_names)):
                    if not variant_names[i] or not variant_names[i].strip():
                        continue
                    
                    variant_id = variant_ids[i] if i < len(variant_ids) else None
                    
                    if variant_id and variant_id != '' and variant_id in existing_variant_ids:
                        # Update existing variant
                        try:
                            variant = ProductVariant.query.get(int(variant_id))
                            if variant:
                                # Handle variant stock dengan benar
                                old_variant_stock = variant.stock or 0
                                try:
                                    new_variant_stock = int(variant_stocks[i]) if i < len(variant_stocks) and variant_stocks[i] else 0
                                except:
                                    new_variant_stock = 0
                                
                                if old_variant_stock != new_variant_stock:
                                    stock_log = StockLog(
                                        product_id=product.id,
                                        product_name=f"{product.name} - {variant_names[i]}",
                                        variant_id=variant.id,
                                        type='adjust',
                                        amount=new_variant_stock - old_variant_stock,
                                        reason='manual_update',
                                        previous_stock=old_variant_stock,
                                        new_stock=new_variant_stock,
                                        created_by=current_user.id,
                                        created_at=now_utc.replace(tzinfo=None)
                                    )
                                    db.session.add(stock_log)
                                
                                variant.name = variant_names[i].strip()
                                try:
                                    variant.price = float(variant_prices[i]) if i < len(variant_prices) and variant_prices[i] else 0
                                except:
                                    variant.price = 0
                                
                                variant.stock = new_variant_stock
                                variant.sku = variant_skus[i] if i < len(variant_skus) and variant_skus[i] else None
                                variant.barcode = variant_barcodes[i] if i < len(variant_barcodes) and variant_barcodes[i] else None
                                
                                try:
                                    variant.weight = int(variant_weights[i]) if i < len(variant_weights) and variant_weights[i] else None
                                except:
                                    variant.weight = None
                                
                                variant.dimensions = variant_dimensions[i] if i < len(variant_dimensions) and variant_dimensions[i] else None
                                
                                updated_variant_ids.add(variant_id)
                        except Exception as e:
                            app.logger.error(f"Error updating variant {variant_id}: {str(e)}")
                            continue
                    else:
                        # Create new variant
                        try:
                            price = float(variant_prices[i]) if i < len(variant_prices) and variant_prices[i] else 0
                        except:
                            price = 0
                        
                        try:
                            stock = int(variant_stocks[i]) if i < len(variant_stocks) and variant_stocks[i] else 0
                        except:
                            stock = 0
                        
                        variant = ProductVariant(
                            product_id=product.id,
                            name=variant_names[i].strip(),
                            price=price,
                            stock=stock,
                            sku=variant_skus[i] if i < len(variant_skus) and variant_skus[i] else None,
                            barcode=variant_barcodes[i] if i < len(variant_barcodes) and variant_barcodes[i] else None,
                            weight=int(variant_weights[i]) if i < len(variant_weights) and variant_weights[i] else None,
                            dimensions=variant_dimensions[i] if i < len(variant_dimensions) and variant_dimensions[i] else None,
                            alert_at=5
                        )
                        db.session.add(variant)
                        db.session.flush()
                        updated_variant_ids.add(str(variant.id))
                        
                        # Log stock addition for new variant
                        if stock > 0:
                            stock_log = StockLog(
                                product_id=product.id,
                                product_name=f"{product.name} - {variant_names[i]}",
                                variant_id=variant.id,
                                type='add',
                                amount=stock,
                                reason='manual_update',
                                previous_stock=0,
                                new_stock=stock,
                                created_by=current_user.id,
                                created_at=now_utc.replace(tzinfo=None)
                            )
                            db.session.add(stock_log)
                
                # Delete variants that weren't updated
                variants_to_delete = existing_variant_ids - updated_variant_ids
                if variants_to_delete:
                    # First, delete stock logs for these variants
                    StockLog.query.filter(
                        StockLog.variant_id.in_([int(vid) for vid in variants_to_delete])
                    ).delete(synchronize_session=False)
                    
                    # Then delete the variants
                    ProductVariant.query.filter(
                        ProductVariant.id.in_([int(vid) for vid in variants_to_delete])
                    ).delete(synchronize_session=False)
                
                # === 7. UPDATE TIMESTAMP ===
                product.updated_at = now_utc.replace(tzinfo=None)
                
                # === 8. COMMIT ===
                db.session.commit()
                
                return jsonify({
                    'success': True,
                    'message': 'Product updated successfully!',
                    'product_id': product.id
                }), 200
        
        except Exception as e:
            db.session.rollback()
            import traceback
            traceback.print_exc()
            return jsonify({
                'success': False,
                'message': f'Error updating product: {str(e)}',
                'error': str(e)
            }), 500


    # ========== API DELETE PRODUCT (LENGKAP) ==========
    @app.route('/api/product/delete/<int:product_id>', methods=['DELETE'])
    @login_required
    def api_delete_product(product_id):
        """API untuk delete produk dengan handling lengkap"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            product = Product.query.get_or_404(product_id)
            
            # Delete associated image file
            if product.image:
                image_path = os.path.join(app.config['UPLOAD_FOLDER'], product.image)
                if os.path.exists(image_path):
                    os.remove(image_path)
            
            # Delete stock logs for this product
            StockLog.query.filter_by(product_id=product_id).delete()
            
            # Delete purchase order items
            PurchaseOrderItem.query.filter_by(product_id=product_id).delete()
            
            # Delete transaction items
            TransactionItem.query.filter_by(product_id=product_id).delete()
            
            # Delete the product (cascade will delete variants)
            db.session.delete(product)
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Product deleted successfully'
            }), 200
        
        except Exception as e:
            db.session.rollback()
            return jsonify({
                'success': False,
                'message': f'Error deleting product: {str(e)}',
                'error': str(e)
            }), 500


  
        
        
        
        
        

    # ========== ADMIN ANALYTICS (TIMOR-LESTE) ==========
    @app.route('/admin/analytics')
    @login_required
    def admin_analytics():
        """Admin Analytics – laporan keuangan & kas (TIMOR-LESTE TIMEZONE)"""
        if not current_user.is_admin():
            flash('Akses ditolak! Hanya administrator yang bisa mengakses.', 'danger')
            return redirect(url_for('cashier_dashboard'))

        # ========== SETUP TIMOR-LESTE TIMEZONE ==========
        tl_tz = pytz.timezone('Asia/Dili')
        now_tl = datetime.now(tl_tz)
        
        # =========================
        # RENTANG TANGGAL (7 HARI TERAKHIR TIMOR-LESTE)
        # =========================
        end_date_tl = now_tl
        start_date_tl = end_date_tl - timedelta(days=6)
        
        # Convert ke UTC untuk query database
        start_date_utc = start_date_tl.astimezone(pytz.utc)
        end_date_utc = end_date_tl.astimezone(pytz.utc)
        
        # Convert ke naive datetime
        start_date = start_date_utc.replace(tzinfo=None)
        end_date = end_date_utc.replace(tzinfo=None)
        
        # =========================
        # TOTAL TRANSAKSI & SALES
        # =========================
        completed_transactions = Transaction.query.filter(
            Transaction.status == 'completed',
            Transaction.created_at >= start_date,
            Transaction.created_at <= end_date
        ).all()

        total_sales = sum(t.total_amount for t in completed_transactions)
        total_transactions = len(completed_transactions)

        # =========================
        # CASH DRAWER (7 HARI TERAKHIR)
        # =========================
        cash_in = db.session.query(
            func.coalesce(func.sum(CashDrawer.cash_in), 0)
        ).filter(
            CashDrawer.opened_at >= start_date,
            CashDrawer.opened_at <= end_date
        ).scalar() or 0

        cash_out = db.session.query(
            func.coalesce(func.sum(CashDrawer.cash_out), 0)
        ).filter(
            CashDrawer.opened_at >= start_date,
            CashDrawer.opened_at <= end_date
        ).scalar() or 0

        net_cash = cash_in - cash_out

        # =========================
        # CHART CASH FLOW 7 HARI (TIMOR-LESTE)
        # =========================
        daily_cash = {}
        for i in range(7):
            d = (end_date_tl - timedelta(days=(6 - i))).strftime('%Y-%m-%d')
            daily_cash[d] = {'cash_in': 0, 'cash_out': 0}

        # Convert date range ke UTC untuk query
        start_range_utc = (end_date_tl - timedelta(days=6)).astimezone(pytz.utc).replace(tzinfo=None)
        end_range_utc = end_date_tl.astimezone(pytz.utc).replace(tzinfo=None)
        
        drawers = CashDrawer.query.filter(
            CashDrawer.opened_at >= start_range_utc,
            CashDrawer.opened_at <= end_range_utc
        ).all()

        for d in drawers:
            # Convert created_at ke Timor-Leste untuk grouping
            if d.opened_at:
                opened_tl = pytz.utc.localize(d.opened_at).astimezone(tl_tz)
                date_str = opened_tl.strftime('%Y-%m-%d')
                if date_str in daily_cash:
                    daily_cash[date_str]['cash_in'] += d.cash_in or 0
                    daily_cash[date_str]['cash_out'] += d.cash_out or 0

        days = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sab', 'Dom']
        chart_labels = []
        chart_cash_in = []
        chart_cash_out = []

        for i in range(7):
            date = end_date_tl - timedelta(days=(6 - i))
            date_str = date.strftime('%Y-%m-%d')

            chart_labels.append(f"{days[date.weekday()]}\n{date.strftime('%d/%m')}")
            chart_cash_in.append(daily_cash[date_str]['cash_in'])
            chart_cash_out.append(daily_cash[date_str]['cash_out'])

        # =========================
        # PERFORMA KASIR (7 HARI TERAKHIR)
        # =========================
        cashier_stats = db.session.query(
            User.username,
            func.count(Transaction.id).label('total_transactions'),
            func.sum(Transaction.total_amount).label('total_sales')
        ).join(
            Transaction, Transaction.cashier_id == User.id
        ).filter(
            Transaction.status == 'completed',
            Transaction.created_at >= start_date,
            Transaction.created_at <= end_date
        ).group_by(User.username).order_by(
            func.sum(Transaction.total_amount).desc()
        ).all()

        formatted_cashiers = []
        for username, total_trx, total_sales_cashier in cashier_stats:
            formatted_cashiers.append({
                'username': username,
                'total_transactions': int(total_trx),
                'total_sales': float(total_sales_cashier or 0)
            })

        # =========================
        # CASH DRAWER TERBARU
        # =========================
        recent_drawers = CashDrawer.query.order_by(
            CashDrawer.opened_at.desc()
        ).limit(10).all()
        
        # Convert timestamps to Timor-Leste for display
        for drawer in recent_drawers:
            if drawer.opened_at:
                drawer.opened_at_tl = pytz.utc.localize(drawer.opened_at).astimezone(tl_tz)
            if drawer.closed_at:
                drawer.closed_at_tl = pytz.utc.localize(drawer.closed_at).astimezone(tl_tz)

        # =========================
        # RENDER
        # =========================
        return render_template(
            'admin/analytics.html',
            user=current_user,
            
            # Ringkasan
            total_sales=total_sales,
            total_transactions=total_transactions,
            cash_in=cash_in,
            cash_out=cash_out,
            net_cash=net_cash,
            
            # Chart
            chart_labels=chart_labels,
            chart_cash_in=chart_cash_in,
            chart_cash_out=chart_cash_out,
            
            # Tabel
            cashier_stats=formatted_cashiers,
            recent_drawers=recent_drawers,
            
            # Filter tanggal (Timor-Leste)
            start_date=start_date_tl.strftime('%Y-%m-%d'),
            end_date=end_date_tl.strftime('%Y-%m-%d'),
            
            # Timezone info
            timezone='Timor-Leste (Asia/Dili)',
            current_time=now_tl.strftime('%d/%m/%Y %H:%M:%S')
        )

    # ========== ITEM LIBRARY ROUTES ==========
    @app.route('/admin/items/create', methods=['GET', 'POST'])
    @login_required
    def admin_create_item():
        if not current_user.is_admin():
            flash('Access denied!', 'danger')
            return redirect(url_for('cashier_dashboard'))

        if request.method == 'POST':
            try:
                # === 1. BASIC PRODUCT INFO ===
                product_name = request.form.get('product_name')
                description = request.form.get('description')
                category_name = request.form.get('category')
                brand = request.form.get('brand')
                status = request.form.get('status', 'active')
                
                # Parse tax dengan handling untuk empty string
                tax_str = request.form.get('tax', '0')
                tax_rate = float(tax_str) if tax_str else 0.0
                
                # === 2. BOOLEAN FIELDS ===
                requires_prescription = 'requires_prescription' in request.form
                has_expiry_date = 'has_expiry_date' in request.form
                track_inventory = 'track_inventory' in request.form
                track_cogs = 'track_cogs' in request.form
                
                # === 3. INVENTORY SETTINGS ===
                track_stock = 'track_stock' in request.form if track_inventory else False
                
                # Parse stock dengan handling untuk empty string
                stock_str = request.form.get('main_in_stock', '')
                stock = None
                if track_stock and stock_str:
                    try:
                        stock = int(stock_str)
                    except ValueError:
                        stock = 0
                
                # Parse low_stock_alert dengan handling untuk empty string
                low_stock_alert_str = request.form.get('main_alert_at', '10')
                low_stock_alert = 10  # default
                if low_stock_alert_str:
                    try:
                        low_stock_alert = int(low_stock_alert_str)
                    except ValueError:
                        low_stock_alert = 10
                
                # === 4. VALIDATION ===
                if not product_name:
                    flash('Product name is required', 'danger')
                    return redirect(url_for('admin_create_item'))
                
                # === 5. HANDLE CATEGORY ===
                category = None
                if category_name and category_name != '' and category_name != 'Uncategorized':
                    category = Category.query.filter_by(name=category_name).first()
                    if not category:
                        category = Category(name=category_name)
                        db.session.add(category)
                        db.session.flush()  # Get category ID
                
                # === 6. HANDLE IMAGE ===
                image_filename = None
                if 'product_image' in request.files:
                    file = request.files['product_image']
                    if file and file.filename != '':
                        if allowed_file(file.filename):
                            filename = secure_filename(file.filename)
                            unique_filename = f"{uuid.uuid4().hex}_{filename}"
                            # Create upload directory if not exists
                            upload_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'products')
                            os.makedirs(upload_dir, exist_ok=True)
                            file_path = os.path.join(upload_dir, unique_filename)
                            file.save(file_path)
                            image_filename = f"products/{unique_filename}"
                
                # === 7. CREATE PRODUCT ===
                # Get current time in Timor-Leste, then convert to UTC for storage
                tl_tz = pytz.timezone('Asia/Dili')
                now_tl = datetime.now(tl_tz)
                now_utc = now_tl.astimezone(pytz.utc)
                
                product = Product(
                    name=product_name,
                    description=description,
                    category_id=category.id if category else None,
                    price=0,
                    brand=brand if brand and brand != 'Unbranded' else None,
                    status=status,
                    tax_rate=tax_rate,
                    requires_prescription=requires_prescription,
                    has_expiry_date=has_expiry_date,
                    track_inventory=track_inventory,
                    stock=stock,
                    low_stock_alert=low_stock_alert,
                    track_cogs=track_cogs,
                    image=image_filename,
                    created_by=current_user.id,
                    created_at=now_utc.replace(tzinfo=None),  # Store as naive UTC
                    updated_at=now_utc.replace(tzinfo=None)
                )
                
                db.session.add(product)
                db.session.flush()
                product_id = product.id
                
                # === 8. HANDLE VARIANTS ===
                variant_names = request.form.getlist('variant_names[]')
                variant_prices = request.form.getlist('variant_prices[]')
                variant_skus = request.form.getlist('variant_skus[]')
                variant_barcodes = request.form.getlist('variant_barcodes[]')
                variant_weights = request.form.getlist('variant_weights[]')
                variant_dimensions = request.form.getlist('variant_dimensions[]')
                
                # Get inventory tracking for variants
                variant_track_stock_indices = request.form.getlist('variant_track_stock[]')
                variant_in_stock = request.form.getlist('variant_in_stock[]')
                variant_alert_at = request.form.getlist('variant_alert_at[]')
                
                # Convert tracked indices to set for quick lookup
                tracked_indices = set(variant_track_stock_indices)
                
                variants_added = 0
                
                for i in range(len(variant_names)):
                    variant_name = variant_names[i]
                    if not variant_name or not variant_name.strip():
                        continue
                    
                    # Check if this variant index is in tracked indices
                    track_this_variant = str(i) in tracked_indices
                    
                    # Get stock dengan handling untuk empty string
                    stock = None
                    if track_this_variant and i < len(variant_in_stock):
                        stock_str = variant_in_stock[i]
                        if stock_str:  # Cek jika tidak kosong
                            try:
                                stock = int(stock_str)
                            except ValueError:
                                stock = None
                    
                    # Get alert_at dengan handling untuk empty string
                    alert_at_value = None
                    if track_this_variant and i < len(variant_alert_at):
                        alert_str = variant_alert_at[i]
                        if alert_str:  # Cek jika tidak kosong
                            try:
                                alert_at_value = int(alert_str)
                            except ValueError:
                                alert_at_value = None
                    
                    # Parse price dengan handling untuk empty string
                    price = 0
                    if i < len(variant_prices):
                        price_str = variant_prices[i]
                        if price_str:  # Cek jika tidak kosong
                            try:
                                price = float(price_str)
                            except ValueError:
                                price = 0
                    
                    # Parse weight dengan handling untuk empty string
                    weight = None
                    if i < len(variant_weights):
                        weight_str = variant_weights[i]
                        if weight_str:  # Cek jika tidak kosong
                            try:
                                weight = int(weight_str)
                            except ValueError:
                                weight = None
                    
                    # Create variant
                    variant = ProductVariant(
                        product_id=product_id,
                        name=variant_name.strip(),
                        price=price,
                        sku=variant_skus[i] if i < len(variant_skus) and variant_skus[i] else None,
                        barcode=variant_barcodes[i] if i < len(variant_barcodes) and variant_barcodes[i] else None,
                        weight=weight,
                        dimensions=variant_dimensions[i] if i < len(variant_dimensions) and variant_dimensions[i] else None,
                        stock=stock,
                        alert_at=alert_at_value if alert_at_value else 5  # Default value
                    )
                    
                    db.session.add(variant)
                    variants_added += 1
                    
                    # Create stock log for variant if tracking is enabled
                    if track_this_variant and stock and stock > 0:
                        stock_log = StockLog(
                            product_id=product_id,
                            product_name=f"{product_name} - {variant_name.strip()}",
                            type='add',
                            amount=stock,
                            reason='initial_stock',
                            previous_stock=0,
                            new_stock=stock,
                            created_by=current_user.id,
                            created_at=now_utc.replace(tzinfo=None)
                        )
                        db.session.add(stock_log)
                
                # === 9. VALIDATE AT LEAST ONE VARIANT ===
                if variants_added == 0:
                    flash('At least one variant is required', 'danger')
                    db.session.rollback()
                    return redirect(url_for('admin_create_item'))
                
                # === 10. STOCK LOG FOR MAIN PRODUCT ===
                if track_stock and stock and stock > 0:
                    stock_log = StockLog(
                        product_id=product_id,
                        product_name=f"{product_name} (Main)",
                        type='add',
                        amount=stock,
                        reason='initial_stock',
                        previous_stock=0,
                        new_stock=stock,
                        created_by=current_user.id,
                        created_at=now_utc.replace(tzinfo=None)
                    )
                    db.session.add(stock_log)
                
                # === 11. COMMIT ===
                db.session.commit()
                flash('Product created successfully!', 'success')
                return redirect(url_for('admin_items'))
                
            except Exception as e:
                db.session.rollback()
                app.logger.error(f'Error creating product: {str(e)}')
                flash(f'Error creating product: {str(e)}', 'danger')
                return redirect(url_for('admin_create_item'))
        
        # GET request
        categories = Category.query.order_by(Category.name).all()
        return render_template('admin/Library/itemlibrary/createitem.html', categories=categories)


        # routes/admin_routes.py - Dalam fungsi admin_items()
    # routes/admin_routes.py - Dalam fungsi admin_items()

    @app.route('/admin/items')
    @login_required
    def admin_items():
        if not current_user.is_admin():
            flash('Access denied!', 'danger')
            return redirect(url_for('cashier_dashboard'))

        # Pagination
        page = request.args.get('page', 1, type=int)
        per_page = 10
        
        # Search and filter
        search = request.args.get('search', '')
        status = request.args.get('status', '')
        category_id = request.args.get('category_id', type=int)
        
        # Build query - PASTIKAN eager loading BENAR
        query = Product.query.options(
            db.joinedload(Product.category),
            db.joinedload(Product.variants)
        )
        
        # Apply filters
        if search:
            query = query.filter(
                db.or_(
                    Product.name.ilike(f'%{search}%'),
                    Product.description.ilike(f'%{search}%'),
                    Product.brand.ilike(f'%{search}%')
                )
            )
        
        if status and status in ['active', 'inactive', 'draft']:
            query = query.filter(Product.status == status)
        
        if category_id:
            query = query.filter(Product.category_id == category_id)
        
        # Order and paginate
        products = query.order_by(Product.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        # Get categories for filter dropdown
        categories = Category.query.order_by(Category.name).all()
        
        # ========== PERHITUNGAN STOCK YANG LEBIH SEDERHANA ==========
        
        # 1. TOTAL STOCK - Hitung dari produk di halaman ini saja
        total_stock = 0
        low_stock_count = 0
        active_count = 0
        
        for product in products.items:
            # Hitung stock product ini
            product_total_stock = product.stock or 0
            
            # Tambahkan stock dari variants
            if product.variants:
                for variant in product.variants:
                    # DEBUG: Log variant data
                    print(f"DEBUG - Product: {product.name}, Variant: {variant.name}, Stock: {variant.stock}")
                    product_total_stock += variant.stock or 0
            
            total_stock += product_total_stock
            
            # Hitung low stock
            low_stock_alert = product.low_stock_alert or 10
            if product_total_stock > 0 and product_total_stock <= low_stock_alert:
                low_stock_count += 1
            
            # Hitung active products
            if product.status == 'active':
                active_count += 1
        
        print(f"DEBUG - Total Stock: {total_stock}, Low Stock Count: {low_stock_count}, Active Count: {active_count}")
        
        return render_template(
            'admin/Library/itemlibrary/itemlibrary.html',
            user=current_user,
            products=products,
            categories=categories,
            current_status=status,
            current_category=category_id,
            search_query=search,
            total_stock=total_stock,
            low_stock_count=low_stock_count,
            active_products_count=active_count
        )
        


    @app.route('/admin/api/purchase-order/stats')
    @login_required
    @admin_required
    def api_purchase_order_stats():
        """API untuk mendapatkan statistik purchase order real-time"""
        try:
            # Hitung status
            pending = PurchaseOrder.query.filter_by(status='pending').count()
            approved = PurchaseOrder.query.filter_by(status='approved').count()
            fulfilled = PurchaseOrder.query.filter_by(status='fulfilled').count()
            cancelled = PurchaseOrder.query.filter_by(status='cancelled').count()
            
            # Hitung total orders
            total_orders = PurchaseOrder.query.count()
            
            # Hitung total value
            total_value = db.session.query(
                func.coalesce(func.sum(PurchaseOrder.total_amount), 0)
            ).scalar() or 0
            
            # Hitung average purchase
            avg_purchase = total_value / total_orders if total_orders > 0 else 0
            
            return jsonify({
                'success': True,
                'pending': pending,
                'approved': approved,
                'fulfilled': fulfilled,
                'cancelled': cancelled,
                'total_orders': total_orders,
                'total_value': float(total_value),
                'avg_purchase': float(avg_purchase)
            })
            
        except Exception as e:
            app.logger.error(f'Error in purchase order stats API: {str(e)}')
            return jsonify({
                'success': False,
                'message': 'Error loading statistics'
            }), 500


    # routes/admin_routes.py - Tambahkan route berikut

    @app.route('/admin/api/category-stats')
    @login_required
    @admin_required
    def api_category_stats():
        """API untuk mendapatkan statistik kategori real-time"""
        try:
            # Hitung total kategori
            total_categories = Category.query.count()
            
            # Hitung total produk
            total_products = Product.query.count()
            
            # Hitung produk uncategorized
            uncategorized_products = Product.query.filter(
                (Product.category_id.is_(None)) | (Product.category_id == '')
            ).count()
            
            # Hitung statistik per kategori
            categories = Category.query.all()
            category_stats = []
            
            for category in categories:
                product_count = Product.query.filter_by(category_id=category.id).count()
                category_stats.append({
                    'category_id': category.id,
                    'category_name': category.name,
                    'product_count': product_count
                })
            
            return jsonify({
                'success': True,
                'total_categories': total_categories,
                'total_products': total_products,
                'uncategorized_products': uncategorized_products,
                'category_stats': category_stats
            })
            
        except Exception as e:
            app.logger.error(f'Error in category stats API: {str(e)}')
            return jsonify({
                'success': False,
                'message': 'Error loading category statistics'
            }), 500

    @app.route('/admin/api/product/<int:product_id>/variants')
    @login_required
    @admin_required
    def api_product_variants(product_id):
        """API untuk mendapatkan variants produk"""
        try:
            product = Product.query.get_or_404(product_id)
            
            variants = []
            if product.variants:
                for variant in product.variants:
                    variants.append({
                        'id': variant.id,
                        'name': variant.name or 'Default',
                        'sku': variant.sku or 'N/A',
                        'price': float(variant.price) if variant.price else 0,
                        'stock': variant.stock or 0,
                        'barcode': variant.barcode or ''
                    })
            
            return jsonify({
                'success': True,
                'product_name': product.name,
                'variants': variants
            })
            
        except Exception as e:
            app.logger.error(f'Error loading variants: {str(e)}')
            return jsonify({
                'success': False,
                'message': 'Error loading product variants'
            }), 500
        
        
        
        
        
    @app.route('/admin/product/details/<int:product_id>')
    @login_required
    def get_product_details(product_id):
        """Get product details for popup modal"""
        if not current_user.is_admin():
            return jsonify({'error': 'Access denied'}), 403
        
        try:
            # Get product with category and variants
            product = Product.query.options(
                db.joinedload(Product.category),
                db.joinedload(Product.variants)
            ).get(product_id)
            
            if not product:
                return jsonify({'error': 'Product not found'}), 404
            
            # Calculate total stock
            total_stock = product.stock or 0
            if product.variants:
                total_stock += sum(variant.stock or 0 for variant in product.variants)
            
            # Convert timestamps to Timor-Leste for display
            tl_tz = pytz.timezone('Asia/Dili')
            created_at_tl = None
            if product.created_at:
                created_at_tl = pytz.utc.localize(product.created_at).astimezone(tl_tz)
            
            # Prepare response data
            response_data = {
                'success': True,
                'id': product.id,
                'name': product.name,
                'description': product.description or '',
                'brand': product.brand or '',
                'status': product.status,
                'stock': product.stock or 0,
                'total_stock': total_stock,
                'image': product.image or '',
                'created_at': created_at_tl.strftime('%Y-%m-%d %H:%M:%S') if created_at_tl else '',
                'created_at_tl': created_at_tl.strftime('%d/%m/%Y %H:%M') if created_at_tl else '',
                'category': {
                    'id': product.category.id if product.category else None,
                    'name': product.category.name if product.category else 'Uncategorized'
                },
                'variants': []
            }
            
            # Add variants if any
            if product.variants:
                for variant in product.variants:
                    variant_data = {
                        'id': variant.id,
                        'name': variant.name,
                        'price': float(variant.price) if variant.price else 0,
                        'stock': variant.stock or 0,
                        'sku': variant.sku or '',
                        'barcode': variant.barcode or ''
                    }
                    response_data['variants'].append(variant_data)
            
            return jsonify(response_data)
            
        except Exception as e:
            print(f"Error in get_product_details: {str(e)}")
            return jsonify({
                'success': False,
                'error': 'Failed to load product details',
                'message': str(e)
            }), 500


    @app.route('/admin/product/edit/<int:product_id>')
    @login_required
    def get_product_for_edit(product_id):
        """Get product data for edit modal"""
        if not current_user.is_admin():
            return jsonify({'error': 'Access denied'}), 403
        
        try:
            product = Product.query.options(
                db.joinedload(Product.category)
            ).get(product_id)
            
            if not product:
                return jsonify({'error': 'Product not found'}), 404
            
            # Simple data for edit form
            response_data = {
                'success': True,
                'id': product.id,
                'name': product.name,
                'description': product.description or '',
                'brand': product.brand or '',
                'status': product.status,
                'category_id': product.category.id if product.category else '',
                'track_inventory': product.track_inventory or False,
                'stock': product.stock or ''
            }
            
            return jsonify(response_data)
            
        except Exception as e:
            print(f"Error in get_product_for_edit: {str(e)}")
            return jsonify({
                'success': False,
                'error': 'Failed to load product data',
                'message': str(e)
            }), 500
        
        
    @app.route('/admin/items/get/<int:id>')
    @login_required
    def admin_get_item(id):
        """Get product data for editing via AJAX"""
        if not current_user.is_admin():
            return jsonify({'error': 'Access denied'}), 403
        
        try:
            # Gunakan get() daripada get_or_404() untuk error handling yang lebih baik
            product = Product.query.options(
                db.joinedload(Product.category),
                db.joinedload(Product.variants)
            ).get(id)
            
            if not product:
                return jsonify({'error': 'Product not found'}), 404
            
            # Convert timestamps to Timor-Leste for display
            tl_tz = pytz.timezone('Asia/Dili')
            created_at_tl = None
            if product.created_at:
                created_at_tl = pytz.utc.localize(product.created_at).astimezone(tl_tz)
            
            # Format product data untuk JSON response
            product_data = {
                'id': product.id,
                'name': product.name,
                'description': product.description or '',
                'brand': product.brand or '',
                'status': product.status,
                'tax_rate': float(product.tax_rate) if product.tax_rate else 0,
                'requires_prescription': bool(product.requires_prescription),
                'has_expiry_date': bool(product.has_expiry_date),
                'track_inventory': bool(product.track_inventory),
                'track_cogs': bool(product.track_cogs),
                'stock': int(product.stock) if product.stock is not None else 0,
                'low_stock_alert': int(product.low_stock_alert) if product.low_stock_alert else 10,
                'image': product.image or '',
                'created_at': created_at_tl.isoformat() if created_at_tl else None,
                'created_at_tl': created_at_tl.strftime('%d/%m/%Y %H:%M') if created_at_tl else None,
                'category': {
                    'id': product.category.id if product.category else None,
                    'name': product.category.name if product.category else 'Uncategorized'
                } if product.category else None,
                'variants': []
            }
            
            # Handle variants safely
            if product.variants:
                for variant in product.variants:
                    try:
                        variant_data = {
                            'id': variant.id,
                            'name': variant.name or '',
                            'price': float(variant.price) if variant.price else 0,
                            'stock': int(variant.stock) if variant.stock is not None else 0,
                            'sku': variant.sku or '',
                            'barcode': variant.barcode or '',
                            'weight': int(variant.weight) if variant.weight else None,
                            'dimensions': variant.dimensions or '',
                            'alert_at': int(variant.alert_at) if variant.alert_at else 5
                        }
                        product_data['variants'].append(variant_data)
                    except Exception as e:
                        print(f"Error processing variant {variant.id}: {str(e)}")
                        continue
            
            return jsonify(product_data)
        
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"Error in admin_get_item for product {id}:")
            print(error_details)
            return jsonify({
                'error': 'Internal server error',
                'details': str(e),
                'traceback': error_details
            }), 500


    @app.route('/admin/items/update/<int:id>', methods=['POST'])
    @login_required
    def admin_update_item(id):
        if not current_user.is_admin():
            flash('Access denied!', 'danger')
            return redirect(url_for('cashier_dashboard'))

        try:
            product = Product.query.get_or_404(id)
            
            # Get current time in Timor-Leste, then convert to UTC for storage
            tl_tz = pytz.timezone('Asia/Dili')
            now_tl = datetime.now(tl_tz)
            now_utc = now_tl.astimezone(pytz.utc)
            
            # === 1. UPDATE BASIC PRODUCT INFO ===
            product.name = request.form.get('product_name', product.name)
            product.description = request.form.get('description', product.description)
            product.brand = request.form.get('brand', product.brand)
            product.status = request.form.get('status', product.status)
            
            # Handle price (for base product)
            try:
                product.price = float(request.form.get('price', product.price or 0))
            except:
                product.price = 0
            
            # Handle tax rate
            try:
                product.tax_rate = float(request.form.get('tax', product.tax_rate))
            except:
                product.tax_rate = 0
            
            # === 2. UPDATE BOOLEAN FIELDS ===
            product.requires_prescription = 'requires_prescription' in request.form
            product.has_expiry_date = 'has_expiry_date' in request.form
            product.track_inventory = 'track_inventory' in request.form
            product.track_cogs = 'track_cogs' in request.form
            
            # === 3. UPDATE INVENTORY SETTINGS ===
            track_stock = 'track_stock' in request.form if product.track_inventory else False
            
            if track_stock:
                try:
                    new_stock = int(request.form.get('main_in_stock', product.stock or 0))
                    # Log stock change if different
                    if product.stock != new_stock:
                        stock_log = StockLog(
                            product_id=product.id,
                            product_name=f"{product.name} (Main)",
                            type='adjust',
                            amount=new_stock - (product.stock or 0),
                            reason='manual_update',
                            previous_stock=product.stock or 0,
                            new_stock=new_stock,
                            created_by=current_user.id,
                            created_at=now_utc.replace(tzinfo=None)
                        )
                        db.session.add(stock_log)
                    product.stock = new_stock
                except:
                    product.stock = product.stock
            else:
                product.stock = None
            
            # Update low stock alert
            try:
                product.low_stock_alert = int(request.form.get('main_alert_at', product.low_stock_alert))
            except:
                product.low_stock_alert = 10
            
            # === 4. UPDATE CATEGORY ===
            category_id = request.form.get('category_id')
            if category_id and category_id.isdigit():
                category = Category.query.get(int(category_id))
                product.category = category
            else:
                product.category = None
            
            # === 5. UPDATE IMAGE ===
            remove_image = request.form.get('remove_image') == '1'
            
            if remove_image and product.image:
                # Delete old image file
                old_image_path = os.path.join(app.config['UPLOAD_FOLDER'], product.image)
                if os.path.exists(old_image_path):
                    os.remove(old_image_path)
                product.image = None
            
            if 'product_image' in request.files:
                file = request.files['product_image']
                if file and file.filename != '':
                    if allowed_file(file.filename):
                        # Delete old image if exists
                        if product.image:
                            old_image_path = os.path.join(app.config['UPLOAD_FOLDER'], product.image)
                            if os.path.exists(old_image_path):
                                os.remove(old_image_path)
                        
                        # Save new image
                        filename = secure_filename(file.filename)
                        unique_filename = f"{uuid.uuid4().hex}_{filename}"
                        upload_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'products')
                        os.makedirs(upload_dir, exist_ok=True)
                        file_path = os.path.join(upload_dir, unique_filename)
                        file.save(file_path)
                        product.image = f"products/{unique_filename}"
            
            # === 6. UPDATE VARIANTS ===
            variant_ids = request.form.getlist('variant_ids[]')
            variant_names = request.form.getlist('variant_names[]')
            variant_prices = request.form.getlist('variant_prices[]')
            variant_stocks = request.form.getlist('variant_stocks[]')
            variant_skus = request.form.getlist('variant_skus[]')
            variant_barcodes = request.form.getlist('variant_barcodes[]')
            
            # Get existing variant IDs
            existing_variant_ids = {str(v.id) for v in product.variants}
            updated_variant_ids = set()
            
            for i in range(len(variant_names)):
                if not variant_names[i] or not variant_names[i].strip():
                    continue
                
                variant_id = variant_ids[i] if i < len(variant_ids) else None
                
                if variant_id and variant_id in existing_variant_ids:
                    # Update existing variant
                    variant = ProductVariant.query.get(int(variant_id))
                    if variant:
                        # Log stock change if different
                        old_stock = variant.stock or 0
                        try:
                            new_stock = int(variant_stocks[i]) if i < len(variant_stocks) and variant_stocks[i] else 0
                        except:
                            new_stock = 0
                        
                        if old_stock != new_stock:
                            stock_log = StockLog(
                                product_id=product.id,
                                product_name=f"{product.name} - {variant_names[i]}",
                                variant_id=variant.id,
                                type='adjust',
                                amount=new_stock - old_stock,
                                reason='manual_update',
                                previous_stock=old_stock,
                                new_stock=new_stock,
                                created_by=current_user.id,
                                created_at=now_utc.replace(tzinfo=None)
                            )
                            db.session.add(stock_log)
                        
                        variant.name = variant_names[i].strip()
                        try:
                            variant.price = float(variant_prices[i]) if i < len(variant_prices) and variant_prices[i] else 0
                        except:
                            variant.price = 0
                        
                        variant.stock = new_stock
                        variant.sku = variant_skus[i] if i < len(variant_skus) and variant_skus[i] else None
                        variant.barcode = variant_barcodes[i] if i < len(variant_barcodes) and variant_barcodes[i] else None
                        
                        updated_variant_ids.add(variant_id)
                else:
                    # Create new variant
                    try:
                        price = float(variant_prices[i]) if i < len(variant_prices) and variant_prices[i] else 0
                    except:
                        price = 0
                    
                    try:
                        stock = int(variant_stocks[i]) if i < len(variant_stocks) and variant_stocks[i] else 0
                    except:
                        stock = 0
                    
                    variant = ProductVariant(
                        product_id=product.id,
                        name=variant_names[i].strip(),
                        price=price,
                        stock=stock,
                        sku=variant_skus[i] if i < len(variant_skus) and variant_skus[i] else None,
                        barcode=variant_barcodes[i] if i < len(variant_barcodes) and variant_barcodes[i] else None,
                        alert_at=5  # Default alert level
                    )
                    db.session.add(variant)
                    db.session.flush()
                    updated_variant_ids.add(str(variant.id))
            
            # Delete variants that weren't updated
            variants_to_delete = existing_variant_ids - updated_variant_ids
            if variants_to_delete:
                # First, delete stock logs for these variants
                StockLog.query.filter(
                    StockLog.variant_id.in_([int(vid) for vid in variants_to_delete])
                ).delete(synchronize_session=False)
                
                # Then delete the variants
                ProductVariant.query.filter(
                    ProductVariant.id.in_([int(vid) for vid in variants_to_delete])
                ).delete(synchronize_session=False)
            
            # === 7. UPDATE TIMESTAMP ===
            product.updated_at = now_utc.replace(tzinfo=None)
            
            # === 8. COMMIT ===
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Product updated successfully!',
                'product_id': product.id
            }), 200

        except ValueError as e:
            db.session.rollback()
            return jsonify({'success': False, 'error': f'Invalid input value: {str(e)}'}), 400
        except Exception as e:
            db.session.rollback()
            import traceback
            traceback.print_exc()
            return jsonify({'success': False, 'error': f'Error updating product: {str(e)}'}), 500


    @app.route('/admin/items/delete/<int:id>', methods=['POST'])
    @login_required
    def admin_delete_item(id):
        if not current_user.is_admin():
            return jsonify({'error': 'Access denied'}), 403

        try:
            product = Product.query.get_or_404(id)
            
            # Delete associated image file
            if product.image:
                image_path = os.path.join(app.config['UPLOAD_FOLDER'], product.image)
                if os.path.exists(image_path):
                    os.remove(image_path)
            
            # Delete the product (cascade will delete variants)
            db.session.delete(product)
            db.session.commit()

            return jsonify({'success': True, 'message': 'Product deleted successfully'}), 200

        except Exception as e:
            db.session.rollback()
            return jsonify({'error': str(e)}), 500


    @app.route('/admin/items/update_stock/<int:id>', methods=['POST'])
    @login_required
    def admin_update_stock(id):
        """Update stock for a product or variant - ADMIN VERSION"""
        if not current_user.is_admin():
            return jsonify({'error': 'Access denied'}), 403
        
        try:
            data = request.get_json()
            
            # Get current time in Timor-Leste, then convert to UTC for storage
            tl_tz = pytz.timezone('Asia/Dili')
            now_tl = datetime.now(tl_tz)
            now_utc = now_tl.astimezone(pytz.utc)
            
            if 'variant_id' in data:
                # Update variant stock
                variant = ProductVariant.query.get_or_404(data['variant_id'])
                old_stock = variant.stock or 0
                new_stock = data['stock']
                adjustment = new_stock - old_stock
                
                variant.stock = new_stock
                
                # Log stock change
                stock_log = StockLog(
                    product_id=variant.product_id,
                    product_name=f"{variant.product.name} - {variant.name}",
                    variant_id=variant.id,
                    type='adjust' if adjustment != 0 else 'set',
                    amount=adjustment,
                    reason=data.get('reason', 'manual_adjustment'),
                    previous_stock=old_stock,
                    new_stock=new_stock,
                    created_by=current_user.id,
                    created_at=now_utc.replace(tzinfo=None)
                )
                db.session.add(stock_log)
                
            else:
                # Update main product stock
                product = Product.query.get_or_404(id)
                if not product.track_inventory:
                    return jsonify({'success': False, 'message': 'Inventory tracking not enabled for this product'}), 400
                
                old_stock = product.stock or 0
                new_stock = data['stock']
                adjustment = new_stock - old_stock
                
                product.stock = new_stock
                
                # Log stock change
                stock_log = StockLog(
                    product_id=product.id,
                    product_name=f"{product.name} (Main)",
                    type='adjust' if adjustment != 0 else 'set',
                    amount=adjustment,
                    reason=data.get('reason', 'manual_adjustment'),
                    previous_stock=old_stock,
                    new_stock=new_stock,
                    created_by=current_user.id,
                    created_at=now_utc.replace(tzinfo=None)
                )
                db.session.add(stock_log)
            
            db.session.commit()
            return jsonify({'success': True, 'message': 'Stock updated successfully'}), 200
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': str(e)}), 500
        
    # ========== CATEGORY ROUTES ==========
    @app.route('/admin/library/categories')
    @login_required
    @admin_required
    def admin_categories():
        """Categories Management Page"""
        products = Product.query.all()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        categories_query = Category.query.order_by(Category.name)
        paginated_categories = categories_query.paginate(page=page, per_page=per_page)
        total_products = len(products)
        uncategorized_count = len([p for p in products if not p.category_id])
        
        return render_template('admin/Library/categories/categories.html',
                             categories=paginated_categories,
                            total_products=total_products,
                            uncategorized_count=uncategorized_count,
                            per_page=per_page)

    @app.route('/admin/categories/add', methods=['POST'])
    @login_required
    @admin_required
    def admin_add_category():
        name = request.form.get('name')
        description = request.form.get('description')
        
        if not name:
            return jsonify({'success': False, 'message': 'Category name is required'})
        
        # Validasi nama kategori
        name = name.strip()
        if len(name) < 2:
            return jsonify({'success': False, 'message': 'Category name must be at least 2 characters'})
        
        # Cek apakah kategori sudah ada (case-insensitive)
        existing = Category.query.filter(
            func.lower(Category.name) == func.lower(name)
        ).first()
        
        if existing:
            return jsonify({'success': False, 'message': 'Category already exists'})
        
        try:
            new_category = Category(name=name, description=description)
            db.session.add(new_category)
            db.session.commit()
            
            return jsonify({
                'success': True, 
                'message': 'Category added successfully',
                'category': {
                    'id': new_category.id,
                    'name': new_category.name,
                    'description': new_category.description
                }
            })
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': f'Error: {str(e)}'})

    @app.route('/admin/categories/<int:category_id>')
    @login_required
    @admin_required
    def admin_get_category(category_id):
        category = Category.query.get(category_id)
        if not category:
            return jsonify({'success': False, 'message': 'Category not found'}), 404
        
        return jsonify({
            'success': True,
            'category': {
                'id': category.id,
                'name': category.name,
                'description': category.description or ''
            }
        })

    @app.route('/admin/categories/<int:category_id>/update', methods=['POST'])
    @login_required
    @admin_required
    def admin_update_category(category_id):
        category = Category.query.get(category_id)
        if not category:
            return jsonify({'success': False, 'message': 'Category not found'}), 404
        
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        
        if not name:
            return jsonify({'success': False, 'message': 'Category name is required'})
        
        if len(name) < 2:
            return jsonify({'success': False, 'message': 'Category name must be at least 2 characters'})
        
        # Cek apakah nama sudah digunakan oleh kategori lain
        existing = Category.query.filter(
            func.lower(Category.name) == func.lower(name),
            Category.id != category_id
        ).first()
        
        if existing:
            return jsonify({'success': False, 'message': 'Category name already exists'})
        
        try:
            category.name = name
            category.description = description if description else None
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Category updated successfully'})
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': f'Error: {str(e)}'})

    @app.route('/admin/categories/<int:category_id>/delete', methods=['DELETE'])
    @login_required
    @admin_required
    def admin_delete_category(category_id):
        category = Category.query.get(category_id)
        if not category:
            return jsonify({'success': False, 'message': 'Category not found'}), 404
        
        try:
            # Hapus relasi dengan produk (set category menjadi None)
            products_in_category = Product.query.filter_by(category_id=category.id).all()
            for product in products_in_category:
                product.category_id = None
            
            db.session.delete(category)
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Category deleted successfully'})
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': f'Error: {str(e)}'})

    @app.route('/admin/products/uncategorized')
    @login_required
    @admin_required
    def admin_get_uncategorized_products():
        """Get products without category"""
        products = Product.query.filter(
            (Product.category_id.is_(None)) | (Product.category_id == '')
        ).order_by(Product.name).all()
        
        return jsonify({
            'success': True,
            'products': [
                {
                    'id': p.id,
                    'name': p.name,
                    'description': p.description or ''
                }
                for p in products
            ]
        })

    @app.route('/admin/categories/<int:category_id>/assign', methods=['POST'])
    @login_required
    @admin_required
    def admin_assign_category_to_products(category_id):
        """Assign products to a category"""
        category = Category.query.get(category_id)
        if not category:
            return jsonify({'success': False, 'message': 'Category not found'}), 404
        
        data = request.get_json()
        if not data or 'product_ids' not in data:
            return jsonify({'success': False, 'message': 'No products selected'})
        
        product_ids = data['product_ids']
        if not isinstance(product_ids, list):
            return jsonify({'success': False, 'message': 'Invalid product IDs format'})
        
        try:
            products = Product.query.filter(Product.id.in_(product_ids)).all()
            assigned_count = 0
            
            for product in products:
                product.category_id = category.id
                assigned_count += 1
            
            db.session.commit()
            
            return jsonify({
                'success': True, 
                'message': f'Successfully assigned {assigned_count} product(s) to {category.name}',
                'count': assigned_count
            })
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': f'Error: {str(e)}'})
        
    # ========== PURCHASE ORDER ROUTES ==========
    @app.route('/admin/inventory/purchase')
    @login_required
    def admin_inventory_purchase():
        if not current_user.is_admin():
            flash('Akses ditolak!', 'danger')
            return redirect(url_for('cashier_dashboard'))
        
        # ========== GET PAGINATION PARAMETERS ==========
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 25, type=int)
        
        # ========== GET FILTER PARAMETERS ==========
        outlet = request.args.get('outlet', 'All Outlets')
        status = request.args.get('status', 'All Status')
        search = request.args.get('search', '')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # ========== SETUP TIMEZONE ==========
        tl_tz = pytz.timezone('Asia/Dili')
        now_tl = datetime.now(tl_tz)
        today = now_tl.date()
        
        # ========== BUILD QUERY ==========
        query = PurchaseOrder.query
        
        if outlet != 'All Outlets':
            query = query.filter(PurchaseOrder.outlet == outlet)
        
        if status != 'All Status':
            query = query.filter(PurchaseOrder.status == status)
        
        if search:
            query = query.filter(PurchaseOrder.po_number.ilike(f'%{search}%'))
        
        if start_date and end_date:
            try:
                # Parse dates from Timor-Leste format
                start = datetime.strptime(start_date, '%d/%m/%Y')
                end = datetime.strptime(end_date, '%d/%m/%Y')
                end = end.replace(hour=23, minute=59, second=59)
                
                # Convert to UTC for query
                start = tl_tz.localize(start)
                end = tl_tz.localize(end)
                start_utc = start.astimezone(pytz.utc).replace(tzinfo=None)
                end_utc = end.astimezone(pytz.utc).replace(tzinfo=None)
                
                query = query.filter(
                    PurchaseOrder.created_at >= start_utc,
                    PurchaseOrder.created_at <= end_utc
                )
            except ValueError:
                pass
        
        # ========== APPLY PAGINATION ==========
        query = query.order_by(PurchaseOrder.created_at.desc())
        purchase_orders = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        # ========== CONVERT TIMESTAMPS TO TIMOR-LESTE ==========
        for po in purchase_orders.items:
            if po.created_at:
                if po.created_at.tzinfo is None:
                    po_created_utc = pytz.utc.localize(po.created_at)
                else:
                    po_created_utc = po.created_at
                po.created_at_tl = po_created_utc.astimezone(tl_tz)
            
            if po.fulfilled_at:
                if po.fulfilled_at.tzinfo is None:
                    po_fulfilled_utc = pytz.utc.localize(po.fulfilled_at)
                else:
                    po_fulfilled_utc = po.fulfilled_at
                po.fulfilled_at_tl = po_fulfilled_utc.astimezone(tl_tz)
        
        # Calendar data
        year = today.year
        month = today.month
        
        calendar_data = {
            'year': year,
            'month': month,
            'month_name': calendar.month_name[month],
            'weeks': calendar.monthcalendar(year, month)
        }
        
        outlets = ['All Outlets', 'Outlet 1', 'Outlet 2', 'Outlet 3']
        
        # Format dates for display
        if not start_date:
            filter_start_date = today.strftime('%d/%m/%Y')
        else:
            filter_start_date = start_date
        
        if not end_date:
            filter_end_date = today.strftime('%d/%m/%Y')
        else:
            filter_end_date = end_date
        
        # Calculate statistics for the template
        status_summary = {
            'pending': PurchaseOrder.query.filter_by(status='pending').count(),
            'approved': PurchaseOrder.query.filter_by(status='approved').count(),
            'fulfilled': PurchaseOrder.query.filter_by(status='fulfilled').count(),
            'cancelled': PurchaseOrder.query.filter_by(status='cancelled').count()
        }
        
        total_orders = PurchaseOrder.query.count()
        
        total_purchase_value = db.session.query(
            func.coalesce(func.sum(PurchaseOrder.total_amount), 0)
        ).scalar() or 0
        
        avg_purchase = total_purchase_value / total_orders if total_orders > 0 else 0
        
        return render_template(
            'admin/inventory/purchase/purchase.html',
            user=current_user,
            purchase_orders=purchase_orders,  # This is now a pagination object
            outlets=outlets,
            filter_outlet=outlet,
            filter_status=status,
            filter_start_date=filter_start_date,
            filter_end_date=filter_end_date,
            search_query=search,
            calendar_data=calendar_data,
            status_summary=status_summary,
            total_orders=total_orders,
            total_purchase_value=total_purchase_value,
            avg_purchase=avg_purchase,
            per_page=per_page,
            timezone='Timor-Leste (Asia/Dili)',
            current_time=now_tl.strftime('%d/%m/%Y %H:%M:%S')
        )
    
    @app.route('/admin/inventory/purchase/create', methods=['GET', 'POST'])
    @login_required
    def admin_inventory_purchase_create():
        """Create Purchase Order - FIXED VERSION"""
        if not current_user.is_admin():
            flash('Akses ditolak!', 'danger')
            return redirect(url_for('cashier_dashboard'))
        
        if request.method == 'POST':
            try:
                print(f"DEBUG: Form data received: {request.form}")
                
                outlet = request.form.get('outlet')
                supplier_id = request.form.get('supplier_id')
                note = request.form.get('note', '')
                action = request.form.get('action', 'create')
                
                print(f"DEBUG: outlet={outlet}, supplier_id={supplier_id}, action={action}")
                
                # Validasi required fields
                if not outlet or outlet == '':
                    flash('Outlet harus dipilih!', 'danger')
                    return redirect(url_for('admin_inventory_purchase_create'))
                
                # Get supplier name
                supplier_name = None
                if supplier_id and supplier_id != '':
                    try:
                        supplier = Supplier.query.get(int(supplier_id))
                        supplier_name = supplier.name if supplier else None
                        print(f"DEBUG: Supplier found: {supplier_name}")
                    except:
                        supplier_name = None
                
                # Parse selected items dari hidden input - IMPORTANT: Data harus JSON valid
                selected_items_json = request.form.get('selected_items', '[]')
                total_amount_input = request.form.get('total_amount', '0')
                
                print(f"DEBUG: selected_items_json length: {len(selected_items_json)}")
                print(f"DEBUG: total_amount_input: {total_amount_input}")
                
                try:
                    import json
                    selected_items = json.loads(selected_items_json)
                    print(f"DEBUG: Parsed {len(selected_items)} items")
                    
                    # Debug: print item details
                    for i, item in enumerate(selected_items):
                        print(f"DEBUG: Item {i+1}: ID={item.get('id')}, Variant ID={item.get('variant_id')}, "
                            f"Qty={item.get('quantity')}, Price={item.get('price')}")
                            
                except json.JSONDecodeError as e:
                    print(f"DEBUG: JSON decode error: {e}")
                    flash('Format data items tidak valid!', 'danger')
                    return redirect(url_for('admin_inventory_purchase_create'))
                
                if not selected_items or len(selected_items) == 0:
                    flash('Minimal satu item harus ditambahkan!', 'warning')
                    return redirect(url_for('admin_inventory_purchase_create'))
                
                # Validasi total amount
                try:
                    total_amount = float(total_amount_input)
                    if total_amount <= 0:
                        flash('Total amount harus lebih dari 0!', 'danger')
                        return redirect(url_for('admin_inventory_purchase_create'))
                except ValueError as e:
                    print(f"DEBUG: Total amount error: {e}")
                    flash('Format total amount tidak valid!', 'danger')
                    return redirect(url_for('admin_inventory_purchase_create'))
                
                # Generate PO Number
                po_number = f"PO-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4().hex)[:8].upper()}"
                print(f"DEBUG: Generated PO Number: {po_number}")
                
                # Get current time in Timor-Leste, then convert to UTC for storage
                tl_tz = pytz.timezone('Asia/Dili')
                now_tl = datetime.now(tl_tz)
                now_utc = now_tl.astimezone(pytz.utc)
                
                # Create Purchase Order
                purchase_order = PurchaseOrder(
                    po_number=po_number,
                    outlet=outlet,
                    supplier=supplier_name,
                    total_amount=total_amount,
                    note=note,
                    status='pending',
                    created_by=current_user.id,
                    created_at=now_utc.replace(tzinfo=None)
                )
                db.session.add(purchase_order)
                db.session.flush()
                
                print(f"DEBUG: Created PO with ID: {purchase_order.id}")
                
                # Create Purchase Order Items - FIXED: Simpan variant_id dengan benar
                items_added = 0
                for item in selected_items:
                    print(f"DEBUG: Processing item: {item}")
                    
                    product_id = item.get('id')
                    variant_id = item.get('variant_id')  # Ini yang penting untuk variant
                    quantity = item.get('quantity', 1)
                    price = item.get('price', 0)
                    total = item.get('total', 0)
                    
                    # Validate item
                    if not product_id:
                        continue
                    
                    # Get product untuk validasi
                    product = Product.query.get(product_id)
                    if not product:
                        print(f"DEBUG: Product {product_id} not found")
                        continue
                    
                    # Validasi variant_id jika ada
                    if variant_id:
                        variant = ProductVariant.query.get(variant_id)
                        if not variant:
                            print(f"DEBUG: Variant {variant_id} not found")
                            continue
                        if variant.product_id != product_id:
                            print(f"DEBUG: Variant {variant_id} doesn't belong to product {product_id}")
                            continue
                    
                    # Determine unit price
                    unit_price = price
                    if unit_price <= 0:
                        # Try to get price from variant jika ada
                        if variant_id:
                            variant = ProductVariant.query.get(variant_id)
                            if variant and variant.price:
                                unit_price = variant.price
                        else:
                            # Try to get price from main product
                            if product.price:
                                unit_price = product.price
                    
                    # Calculate total if not provided
                    item_total = total
                    if item_total <= 0:
                        item_total = unit_price * quantity
                    
                    # Create PO Item - PASTIKAN variant_id disimpan
                    po_item = PurchaseOrderItem(
                        purchase_order_id=purchase_order.id,
                        product_id=product_id,
                        variant_id=variant_id if variant_id else None,  # Simpan variant_id jika ada
                        quantity=quantity,
                        unit_price=unit_price,
                        total_price=item_total,
                        received_quantity=0
                    )
                    db.session.add(po_item)
                    items_added += 1
                    
                    # Debug info
                    if variant_id:
                        print(f"DEBUG: Added PO item: {product.name} (Variant ID: {variant_id}) x{quantity}")
                    else:
                        print(f"DEBUG: Added PO item: {product.name} (Main Product) x{quantity}")
                
                if items_added == 0:
                    db.session.rollback()
                    flash('Tidak ada item yang valid untuk ditambahkan!', 'danger')
                    return redirect(url_for('admin_inventory_purchase_create'))
                
                # Update PO status based on action
                if action == 'create_and_fulfill':
                    purchase_order.status = 'fulfilled'
                    purchase_order.fulfilled_at = now_utc.replace(tzinfo=None)
                    flash_message = f'Purchase Order & Fulfillment berhasil dibuat ({items_added} item)'
                else:
                    flash_message = f'Purchase Order berhasil dibuat ({items_added} item)'
                
                db.session.commit()
                print(f"DEBUG: Database committed successfully")
                
                flash(flash_message, 'success')
                return redirect(url_for('admin_inventory_purchase'))
                
            except Exception as e:
                db.session.rollback()
                import traceback
                print(f"DEBUG: Error creating purchase order: {str(e)}")
                print(f"DEBUG: Traceback: {traceback.format_exc()}")
                flash(f'Error: {str(e)}', 'danger')
                return redirect(url_for('admin_inventory_purchase_create'))
        
        # GET request
        outlets = ['Main Outlet', 'Outlet 2', 'Outlet 3']
        suppliers = Supplier.query.filter_by(status='Active').order_by(Supplier.name).all()
        
        # Get products with variants
        products = Product.query \
            .options(db.joinedload(Product.variants)) \
            .order_by(Product.name) \
            .all()
        
        print(f"DEBUG: GET request - {len(products)} products, {len(suppliers)} suppliers")
        
        return render_template(
            'admin/inventory/purchase/purchasecreate.html',
            user=current_user,
            outlets=outlets,
            suppliers=suppliers,
            products=products
        )

        
    
    
    @app.route('/api/products/for-purchase')
    @login_required
    def api_products_for_purchase():
        """API untuk mendapatkan produk untuk purchase order"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            products = Product.query \
                .options(db.joinedload(Product.category), db.joinedload(Product.variants)) \
                .order_by(Product.name) \
                .all()
            
            formatted_products = []
            for product in products:
                # Prepare variants
                variants = []
                if product.variants:
                    for variant in product.variants:
                        variants.append({
                            'id': variant.id,
                            'name': variant.name,
                            'sku': variant.sku or '',
                            'price': float(variant.price) if variant.price else 0,
                            'stock': variant.stock or 0
                        })
                
                formatted_products.append({
                    'id': product.id,
                    'name': product.name,
                    'description': product.description or '',
                    'category': product.category.name if product.category else 'Uncategorized',
                    'main_price': float(product.price) if product.price else 0,
                    'main_stock': product.stock or 0,
                    'variants': variants
                })
            
            return jsonify({
                'success': True,
                'products': formatted_products
            })
            
        except Exception as e:
            return jsonify({
                'success': False,
                'message': f'Error: {str(e)}'
            }), 500
    
    
    @app.route('/admin/inventory/purchase/add-item', methods=['GET', 'POST'])
    @login_required
    def admin_inventory_purchase_add_item():
        """Add Item to Purchase Order"""
        if not current_user.is_admin():
            flash('Akses ditolak! Hanya administrator yang bisa mengakses.', 'danger')
            return redirect(url_for('cashier_dashboard'))
        
        if request.method == 'POST':
            item_ids = request.form.getlist('item_ids[]')
            quantities = request.form.getlist('quantities[]')
            
            from flask import session
            session['purchase_items'] = []
            for i, item_id in enumerate(item_ids):
                if item_id and i < len(quantities):
                    quantity = int(quantities[i]) if quantities[i] else 0
                    if quantity > 0:
                        session['purchase_items'].append({
                            'item_id': item_id,
                            'quantity': quantity
                        })
            
            flash('Items berhasil ditambahkan ke purchase order!', 'success')
            return redirect(url_for('admin_inventory_purchase_create'))
        
        search_query = request.args.get('search', '')
        category_filter = request.args.get('category', '')
        
        query = Product.query.options(db.joinedload(Product.variants))
        
        if search_query:
            query = query.filter(
                (Product.name.ilike(f'%{search_query}%')) | 
                (Product.description.ilike(f'%{search_query}%'))
            )
        
        if category_filter and category_filter != 'all':
            try:
                category_id = int(category_filter)
                query = query.filter_by(category_id=category_id)
            except ValueError:
                pass
        
        products = query.order_by(Product.name).all()
        
        categories = Category.query.order_by(Category.name).all()
        
        return render_template('admin/inventory/purchase/purchase_add_item.html',
                             user=current_user,
                             products=products,
                             categories=categories,
                             search_query=search_query,
                             category_filter=category_filter)
    
    # ========== SUPPLIER ROUTES ==========
    @app.route('/admin/inventory/supplier')
    @login_required
    def admin_inventory_supplier():
        if not current_user.is_admin():
            flash('Akses ditolak!', 'danger')
            return redirect(url_for('cashier_dashboard'))
        
        search = request.args.get('search', '')
        status = request.args.get('status', 'All')
        
        query = Supplier.query
        
        if search:
            query = query.filter(
                Supplier.name.ilike(f'%{search}%') |
                Supplier.email.ilike(f'%{search}%') |
                Supplier.phone.ilike(f'%{search}%')
            )
        
        if status != 'All':
            query = query.filter(Supplier.status == status)
        
        suppliers = query.order_by(Supplier.name).all()
        
        # Hitung statistik untuk setiap supplier
        supplier_stats = {}
        for supplier in suppliers:
            total_orders = PurchaseOrder.query.filter_by(supplier=supplier.name).count()
            fulfilled_orders = PurchaseOrder.query.filter_by(
                supplier=supplier.name, 
                status='fulfilled'
            ).count()
            
            supplier_stats[supplier.id] = {
                'total_orders': total_orders,
                'fulfilled_orders': fulfilled_orders
            }
        
        # Hitung stats keseluruhan
        total_suppliers = len(suppliers)
        active_count = len([s for s in suppliers if s.status == 'Active'])
        inactive_count = len([s for s in suppliers if s.status == 'Inactive'])
        
        # Recent purchases (30 hari terakhir)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_purchases = PurchaseOrder.query.filter(
            PurchaseOrder.created_at >= thirty_days_ago
        ).count()
        
        return render_template(
            'admin/inventory/supplier/supplier.html',
            suppliers=suppliers,
            supplier_stats=supplier_stats,
            search_query=search,
            filter_status=status,
            user=current_user,
            total_suppliers=total_suppliers,
            active_count=active_count,
            inactive_count=inactive_count,
            recent_purchases=recent_purchases
        )
    
    @app.route('/admin/inventory/supplier/create', methods=['GET', 'POST'])
    @login_required
    def admin_inventory_supplier_create():
        if not current_user.is_admin():
            flash('Akses ditolak!', 'danger')
            return redirect(url_for('cashier_dashboard'))
        
        if request.method == 'POST':
            supplier = Supplier(
                name=request.form.get('name'),
                phone=request.form.get('phone'),
                email=request.form.get('email'),
                address=request.form.get('address'),
                status=request.form.get('status', 'Active')
            )
            
            db.session.add(supplier)
            db.session.commit()
            
            flash('Supplier berhasil ditambahkan', 'success')
            return redirect(url_for('admin_inventory_supplier'))
        
        return render_template(
            'admin/inventory/supplier/suppliercreate.html',
            user=current_user
        )
    
    @app.route('/admin/inventory/supplier/<int:id>/update', methods=['POST'])
    @login_required
    def admin_inventory_supplier_update(id):
        supplier = Supplier.query.get_or_404(id)
        
        supplier.name = request.form.get('name')
        supplier.phone = request.form.get('phone')
        supplier.email = request.form.get('email')
        supplier.address = request.form.get('address')
        supplier.status = request.form.get('status')
        
        db.session.commit()
        flash('Supplier updated', 'success')
        return redirect(url_for('admin_inventory_supplier'))
    
    @app.route('/admin/inventory/supplier/<int:id>/delete', methods=['POST'])
    @login_required
    def admin_inventory_supplier_delete(id):
        supplier = Supplier.query.get_or_404(id)
        db.session.delete(supplier)
        db.session.commit()
        
        flash('Supplier deleted', 'success')
        return redirect(url_for('admin_inventory_supplier'))
    
    # ========== INVENTORY SUMMARY ==========
   
    @app.route('/admin/inventory/summary')
    @login_required
    def admin_inventory_summary():
        if not current_user.is_admin():
            flash('Akses ditolak!', 'danger')
            return redirect(url_for('cashier_dashboard'))
        
        # ========== GET PAGINATION PARAMETERS ==========
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 25, type=int)
        
        # ========== GET FILTER PARAMETERS ==========
        outlet = request.args.get('outlet', 'All')
        status = request.args.get('status', 'All')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # ========== SETUP TIMEZONE ==========
        tl_tz = pytz.timezone('Asia/Dili')
        now_tl = datetime.now(tl_tz)
        
        # ========== PARSE DATES ==========
        if not start_date:
            start_date_tl = now_tl - timedelta(days=30)
        else:
            try:
                start_date_tl = datetime.strptime(start_date, '%Y-%m-%d')
                start_date_tl = tl_tz.localize(start_date_tl)
            except ValueError:
                start_date_tl = now_tl - timedelta(days=30)
                start_date = None
        
        if not end_date:
            end_date_tl = now_tl.replace(hour=23, minute=59, second=59)
        else:
            try:
                end_date_tl = datetime.strptime(end_date, '%Y-%m-%d')
                end_date_tl = tl_tz.localize(end_date_tl.replace(hour=23, minute=59, second=59))
            except ValueError:
                end_date_tl = now_tl.replace(hour=23, minute=59, second=59)
                end_date = None
        
        # ========== CONVERT TO UTC ==========
        start_date_utc = start_date_tl.astimezone(pytz.utc).replace(tzinfo=None)
        end_date_utc = end_date_tl.astimezone(pytz.utc).replace(tzinfo=None)
        
        # ========== BUILD QUERY ==========
        query = PurchaseOrder.query.filter(
            PurchaseOrder.created_at >= start_date_utc,
            PurchaseOrder.created_at <= end_date_utc
        )
        
        if outlet != 'All':
            query = query.filter(PurchaseOrder.outlet == outlet)
        
        if status != 'All':
            query = query.filter(PurchaseOrder.status == status)
        
        # ========== APPLY PAGINATION ==========
        query = query.order_by(PurchaseOrder.created_at.desc())
        purchase_orders = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        # ========== CONVERT TIMESTAMPS TO TIMOR-LESTE ==========
        for po in purchase_orders.items:
            if po.created_at:
                if po.created_at.tzinfo is None:
                    po_created_utc = pytz.utc.localize(po.created_at)
                else:
                    po_created_utc = po.created_at
                po.created_at_tl = po_created_utc.astimezone(tl_tz)
            
            if po.fulfilled_at:
                if po.fulfilled_at.tzinfo is None:
                    po_fulfilled_utc = pytz.utc.localize(po.fulfilled_at)
                else:
                    po_fulfilled_utc = po.fulfilled_at
                po.fulfilled_at_tl = po_fulfilled_utc.astimezone(tl_tz)
        
        # ========== CALCULATE STATISTICS ==========
        status_summary = {
            'pending': PurchaseOrder.query.filter_by(status='pending').count(),
            'approved': PurchaseOrder.query.filter_by(status='approved').count(),
            'fulfilled': PurchaseOrder.query.filter_by(status='fulfilled').count(),
            'cancelled': PurchaseOrder.query.filter_by(status='cancelled').count()
        }
        
        total_orders = PurchaseOrder.query.count()
        
        total_purchase_value = sum(
            po.total_amount for po in purchase_orders.items if po.total_amount
        )
        
        avg_purchase = (
            total_purchase_value / len(purchase_orders.items)
            if purchase_orders.items else 0
        )
        
        # ========== GET UNIQUE OUTLETS ==========
        outlets_result = db.session.query(PurchaseOrder.outlet).distinct().all()
        outlets = [outlet[0] for outlet in outlets_result if outlet[0]]
        
        # ========== GET CATEGORIES ==========
        categories = Category.query.order_by(Category.name).all()
        
        # ========== FORMAT DATES ==========
        if start_date:
            formatted_start_date = start_date
        else:
            formatted_start_date = (now_tl - timedelta(days=30)).strftime('%Y-%m-%d')
        
        if end_date:
            formatted_end_date = end_date
        else:
            formatted_end_date = now_tl.strftime('%Y-%m-%d')
        
        return render_template(
            'admin/inventory/summary/summary.html',
            purchase_orders=purchase_orders,
            total_purchase_value=total_purchase_value,
            total_orders=total_orders,
            avg_purchase=avg_purchase,
            status_summary=status_summary,
            outlets=outlets,
            categories=categories,
            selected_outlet=outlet,
            selected_status=status,
            start_date=formatted_start_date,
            end_date=formatted_end_date,
            per_page=per_page,
            timezone='Timor-Leste (Asia/Dili)'
        )




    @app.route('/api/admin/inventory/stock-report')
    @login_required
    def api_stock_report():
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403

        try:
            # Get parameters
            start_date = request.args.get('start_date', datetime.now().strftime('%Y-%m-%d'))
            end_date = request.args.get('end_date', start_date)
            
            print(f"=== STOCK REPORT - NON-CUMULATIVE ===")
            print(f"Period: {start_date} to {end_date}")

            # Parse dates
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            end_dt = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
            
            rows = []
            
            # ============================================
            # 1. GET ALL VARIANTS
            # ============================================
            variants = db.session.query(
                ProductVariant.id,
                ProductVariant.name.label('variant_name'),
                ProductVariant.stock.label('current_stock'),
                ProductVariant.alert_at,
                Product.name.label('product_name'),
                Category.name.label('category')
            ).select_from(ProductVariant)\
            .join(Product, ProductVariant.product_id == Product.id)\
            .join(Category, Product.category_id == Category.id)\
            .filter(Product.status == 'active')\
            .order_by(Product.name, ProductVariant.name)\
            .all()
            
            print(f"Total variants: {len(variants)}")
            
            # ============================================
            # 2. PROCESS EACH VARIANT - NON-CUMULATIVE
            # ============================================
            for variant in variants:
                variant_id = variant.id
                
                # ========================================
                # A. PO HANYA DALAM PERIODE INI
                # ========================================
                po_in_period = 0
                po_count = 0
                
                # Query: PO yang CREATED_AT dalam periode
                po_items = db.session.query(PurchaseOrderItem)\
                    .join(PurchaseOrder, PurchaseOrderItem.purchase_order_id == PurchaseOrder.id)\
                    .filter(
                        PurchaseOrderItem.variant_id == variant_id,
                        PurchaseOrder.created_at >= start_dt,
                        PurchaseOrder.created_at < end_dt,
                        PurchaseOrder.status.in_(['approved', 'fulfilled', 'pending'])  # Include pending juga
                    ).all()
                
                for item in po_items:
                    po_in_period += item.quantity
                    po_count += 1
                
                print(f"  Variant {variant.variant_name}: PO in period = {po_in_period}")
                
                # ========================================
                # B. SALES HANYA DALAM PERIODE INI
                # ========================================
                sales_in_period = 0
                sales_count = 0
                
                # Query: Sales yang CREATED_AT dalam periode
                sales_items = db.session.query(TransactionItem)\
                    .join(Transaction, TransactionItem.transaction_id == Transaction.id)\
                    .filter(
                        TransactionItem.variant_id == variant_id,
                        Transaction.status == 'completed',
                        Transaction.created_at >= start_dt,
                        Transaction.created_at < end_dt
                    ).all()
                
                for item in sales_items:
                    sales_in_period += item.quantity
                    sales_count += 1
                
                print(f"  Variant {variant.variant_name}: Sales in period = {sales_in_period}")
                
                # ========================================
                # C. BEGINNING = 0 (Moka style)
                # ========================================
                beginning = 0
                
                # ========================================
                # D. ENDING = BEGINNING + PO_IN_PERIOD - SALES_IN_PERIOD
                # ========================================
                ending = beginning + po_in_period - sales_in_period
                if ending < 0:
                    ending = 0
                
                # ========================================
                # E. CURRENT STOCK (real-time)
                # ========================================
                current_stock = variant.current_stock or 0
                
                # ========================================
                # F. STATUS
                # ========================================
                alert_at = variant.alert_at or 10
                
                if ending <= 0:
                    status = 'out_of_stock'
                    status_label = 'Habis'
                elif ending <= alert_at:
                    status = 'low_stock'
                    status_label = 'Menipis'
                else:
                    status = 'in_stock'
                    status_label = 'Aman'
                
                # ========================================
                # G. CREATE ROW
                # ========================================
                rows.append({
                    'variant_id': variant_id,
                    'product_name': variant.product_name,
                    'variant_name': variant.variant_name,
                    'category': variant.category,
                    'beginning': int(beginning),          # Selalu 0
                    'purchase_order': int(po_in_period),  # Hanya PO periode ini
                    'purchase_order_count': int(po_count),
                    'sales': int(-sales_in_period),       # Minus untuk display
                    'sales_count': int(sales_count),
                    'ending': int(ending),                # 0 + PO_periode - Sales_periode
                    'current_stock': int(current_stock),  # Stok real-time
                    'status': status,
                    'status_label': status_label,
                    'alert_at': alert_at
                })
                
                # Debug output
                if po_in_period > 0 or sales_in_period > 0:
                    print(f"\n{variant.product_name} - {variant.variant_name}:")
                    print(f"  PO (periode): {po_in_period} (from {po_count} PO(s))")
                    print(f"  Sales (periode): {sales_in_period} (from {sales_count} transaction(s))")
                    print(f"  Beginning: {beginning}")
                    print(f"  Ending (0 + {po_in_period} - {sales_in_period}): {ending}")
                    print(f"  Current in DB: {current_stock}")

            # ============================================
            # 3. SUMMARY
            # ============================================
            total_items = len(rows)
            total_po_period = sum(r['purchase_order'] for r in rows)
            total_po_count = sum(r['purchase_order_count'] for r in rows)
            total_sales_period = abs(sum(r['sales'] for r in rows))  # Absolute value
            total_sales_count = sum(r['sales_count'] for r in rows)
            total_ending = sum(r['ending'] for r in rows)
            total_current = sum(r['current_stock'] for r in rows)
            
            # Status counts
            out_of_stock = len([r for r in rows if r['status'] == 'out_of_stock'])
            low_stock = len([r for r in rows if r['status'] == 'low_stock'])
            in_stock = len([r for r in rows if r['status'] == 'in_stock'])
            
            print(f"\n{'='*50}")
            print(f"STOCK REPORT SUMMARY")
            print(f"{'='*50}")
            print(f"Period: {start_date} to {end_date}")
            print(f"Total Items: {total_items}")
            print(f"PO Created in Period: {total_po_period} (from {total_po_count} PO(s))")
            print(f"Sales in Period: {total_sales_period} (from {total_sales_count} transaction(s))")
            print(f"Ending Stock (calculated): {total_ending}")
            print(f"Current Stock (real-time): {total_current}")
            print(f"Status - Habis: {out_of_stock}, Menipis: {low_stock}, Aman: {in_stock}")
            print(f"{'='*50}")
            
            # ============================================
            # 4. RESPONSE
            # ============================================
            response = {
                'success': True,
                'data': {
                    'period': {
                        'start_date': start_date,
                        'end_date': end_date,
                        'note': 'PO and Sales calculated ONLY for this period'
                    },
                    'summary': {
                        'total_items': total_items,
                        'total_purchase_order_qty': total_po_period,
                        'total_purchase_order_count': total_po_count,
                        'total_sales_qty': total_sales_period,
                        'total_sales_count': total_sales_count,
                        'total_ending_stock': total_ending,
                        'total_current_stock': total_current,
                        'out_of_stock_items': out_of_stock,
                        'low_stock_items': low_stock,
                        'in_stock_items': in_stock
                    },
                    'items': rows
                }
            }
            
            return jsonify(response)

        except Exception as e:
            print(f"ERROR: {str(e)}")
            import traceback
            traceback.print_exc()
            return jsonify({
                'success': False,
                'message': 'Error generating stock report'
            }), 500
    # routes/admin_routes.py - Perbaiki route get_purchase_order_details






    # ========== API INVENTORY STOCK REPORT - SEPERTI MOKA ERP ==========
    @app.route('/api/admin/inventory/stock-report/v2')
    @login_required
    def api_inventory_stock_report_v2():
        """API untuk stock report dengan perhitungan Moka ERP style"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            # Get parameters
            start_date_str = request.args.get('start_date')
            end_date_str = request.args.get('end_date')
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 25, type=int)
            search = request.args.get('search', '')
            category = request.args.get('category', 'All')
            status_filter = request.args.get('status', 'All')
            
            # ========== SETUP TIMOR-LESTE TIMEZONE ==========
            tl_tz = pytz.timezone('Asia/Dili')
            
            # Parse dates or use default (last 30 days)
            if not start_date_str or not end_date_str:
                end_date_tl = datetime.now(tl_tz)
                start_date_tl = end_date_tl - timedelta(days=30)
            else:
                try:
                    start_date_tl = datetime.strptime(start_date_str, '%Y-%m-%d')
                    end_date_tl = datetime.strptime(end_date_str, '%Y-%m-%d')
                    start_date_tl = tl_tz.localize(start_date_tl.replace(hour=0, minute=0, second=0))
                    end_date_tl = tl_tz.localize(end_date_tl.replace(hour=23, minute=59, second=59))
                except ValueError:
                    end_date_tl = datetime.now(tl_tz)
                    start_date_tl = end_date_tl - timedelta(days=30)
            
            # Convert to UTC untuk query
            start_date_utc = start_date_tl.astimezone(pytz.utc)
            end_date_utc = end_date_tl.astimezone(pytz.utc)
            
            # ========== QUERY DATA ==========
            # 1. GET ALL ACTIVE PRODUCTS WITH VARIANTS
            query = ProductVariant.query.join(
                Product, ProductVariant.product_id == Product.id
            ).join(
                Category, Product.category_id == Category.id, isouter=True
            ).filter(
                Product.status == 'active'
            )
            
            # Apply filters
            if search:
                search_filter = f"%{search}%"
                query = query.filter(
                    (Product.name.ilike(search_filter)) |
                    (ProductVariant.name.ilike(search_filter)) |
                    (ProductVariant.sku.ilike(search_filter)) |
                    (Category.name.ilike(search_filter))
                )
            
            if category and category != 'All':
                query = query.filter(Category.name == category)
            
            # Get total count
            total_items = query.count()
            
            # Apply pagination
            offset = (page - 1) * per_page
            variants = query.order_by(Product.name, ProductVariant.name)\
                .offset(offset).limit(per_page).all()
            
            # ========== CALCULATE STOCK MOVEMENTS UNTUK SETIAP VARIANT ==========
            report_data = []
            
            for variant in variants:
                # =============================================
                # A. BEGINNING STOCK (stok pada START_DATE)
                # =============================================
                beginning_stock = 0
                
                # Query untuk mendapatkan stok sebelum periode (cumulative)
                if variant.stock:
                    # Get purchase sebelum start_date
                    purchase_before = PurchaseOrderItem.query.join(
                        PurchaseOrder, PurchaseOrderItem.purchase_order_id == PurchaseOrder.id
                    ).filter(
                        PurchaseOrderItem.variant_id == variant.id,
                        PurchaseOrder.created_at < start_date_utc.replace(tzinfo=None),
                        PurchaseOrder.status.in_(['approved', 'fulfilled'])
                    ).with_entities(
                        func.sum(PurchaseOrderItem.quantity).label('total_purchase')
                    ).scalar() or 0
                    
                    # Get sales sebelum start_date
                    sales_before = TransactionItem.query.join(
                        Transaction, TransactionItem.transaction_id == Transaction.id
                    ).filter(
                        TransactionItem.variant_id == variant.id,
                        Transaction.created_at < start_date_utc.replace(tzinfo=None),
                        Transaction.status == 'completed'
                    ).with_entities(
                        func.sum(TransactionItem.quantity).label('total_sales')
                    ).scalar() or 0
                    
                    # Get stock adjustments sebelum start_date
                    adjustments_before = StockLog.query.filter(
                        StockLog.variant_id == variant.id,
                        StockLog.created_at < start_date_utc.replace(tzinfo=None)
                    ).with_entities(
                        func.sum(
                            case(
                                (StockLog.type == 'add', StockLog.amount),
                                (StockLog.type == 'reduce', -StockLog.amount),
                                (StockLog.type == 'adjust', StockLog.amount),
                                else_=0
                            )
                        ).label('total_adjustment')
                    ).scalar() or 0
                    
                    # Calculate beginning stock
                    beginning_stock = purchase_before - sales_before + adjustments_before
                    if beginning_stock < 0:
                        beginning_stock = 0
                
                # =============================================
                # B. PURCHASE ORDER DALAM PERIODE
                # =============================================
                po_in_period = PurchaseOrderItem.query.join(
                    PurchaseOrder, PurchaseOrderItem.purchase_order_id == PurchaseOrder.id
                ).filter(
                    PurchaseOrderItem.variant_id == variant.id,
                    PurchaseOrder.created_at.between(
                        start_date_utc.replace(tzinfo=None),
                        end_date_utc.replace(tzinfo=None)
                    ),
                    PurchaseOrder.status.in_(['approved', 'fulfilled'])
                ).with_entities(
                    func.sum(PurchaseOrderItem.quantity).label('total_purchase')
                ).scalar() or 0
                
                # =============================================
                # C. SALES DALAM PERIODE
                # =============================================
                sales_in_period = TransactionItem.query.join(
                    Transaction, TransactionItem.transaction_id == Transaction.id
                ).filter(
                    TransactionItem.variant_id == variant.id,
                    Transaction.created_at.between(
                        start_date_utc.replace(tzinfo=None),
                        end_date_utc.replace(tzinfo=None)
                    ),
                    Transaction.status == 'completed'
                ).with_entities(
                    func.sum(TransactionItem.quantity).label('total_sales')
                ).scalar() or 0
                
                # =============================================
                # D. ENDING STOCK (calculated)
                # =============================================
                calculated_ending = beginning_stock + po_in_period - sales_in_period
                if calculated_ending < 0:
                    calculated_ending = 0
                
                # =============================================
                # E. CURRENT STOCK (real-time dari database)
                # =============================================
                current_stock = variant.stock or 0
                
                # =============================================
                # F. STOCK STATUS
                # =============================================
                alert_at = variant.alert_at or 10
                
                if current_stock <= 0:
                    status = 'out_of_stock'
                    status_label = 'Out of Stock'
                elif current_stock <= alert_at:
                    status = 'low_stock'
                    status_label = 'Low Stock'
                else:
                    status = 'in_stock'
                    status_label = 'In Stock'
                
                # Apply status filter
                if status_filter != 'All' and status != status_filter:
                    continue
                
                # =============================================
                # G. BUILD REPORT ITEM
                # =============================================
                report_item = {
                    'product_id': variant.product_id,
                    'product_name': variant.product.name,
                    'variant_id': variant.id,
                    'variant_name': variant.name,
                    'sku': variant.sku or '',
                    'category': variant.product.category.name if variant.product.category else 'Uncategorized',
                    
                    # Stock calculations
                    'beginning': int(beginning_stock),
                    'purchase_order': int(po_in_period),
                    'sales': int(-sales_in_period),  # negative untuk display
                    'ending_calculated': int(calculated_ending),
                    'ending_actual': int(current_stock),
                    'current_stock': int(current_stock),
                    
                    # Status
                    'status': status,
                    'status_label': status_label,
                    'alert_at': alert_at,
                    
                    # Validation
                    'stock_match': calculated_ending == current_stock,
                    'variance': current_stock - calculated_ending
                }
                
                report_data.append(report_item)
            
            # ========== CALCULATE SUMMARY ==========
            summary = {
                'total_items': len(report_data),
                'total_beginning': sum(item['beginning'] for item in report_data),
                'total_purchase': sum(item['purchase_order'] for item in report_data),
                'total_sales': abs(sum(item['sales'] for item in report_data)),  # absolute value
                'total_ending_calculated': sum(item['ending_calculated'] for item in report_data),
                'total_ending_actual': sum(item['ending_actual'] for item in report_data),
                'status_counts': {
                    'in_stock': len([i for i in report_data if i['status'] == 'in_stock']),
                    'low_stock': len([i for i in report_data if i['status'] == 'low_stock']),
                    'out_of_stock': len([i for i in report_data if i['status'] == 'out_of_stock'])
                }
            }
            
            # ========== PAGINATION INFO ==========
            total_pages = (total_items + per_page - 1) // per_page if per_page > 0 else 1
            
            pagination = {
                'current_page': page,
                'per_page': per_page,
                'total_items': total_items,
                'total_pages': total_pages,
                'has_prev': page > 1,
                'has_next': page < total_pages
            }
            
            return jsonify({
                'success': True,
                'data': {
                    'period': {
                        'start_date': start_date_tl.strftime('%Y-%m-%d'),
                        'end_date': end_date_tl.strftime('%Y-%m-%d'),
                        'timezone': 'Asia/Dili'
                    },
                    'summary': summary,
                    'items': report_data,
                    'pagination': pagination
                }
            })
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return jsonify({
                'success': False,
                'message': f'Error generating stock report: {str(e)}'
            }), 500









    @app.route('/api/admin/inventory/stock-report/accumulative')
    @login_required
    def api_inventory_stock_report_accumulative():
        """API untuk stock report dengan sistem akumulatif MOKA ERP"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            # ========== PARAMETER & TIMEZONE ==========
            start_date_str = request.args.get('start_date')
            end_date_str = request.args.get('end_date')
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 25, type=int)
            search = request.args.get('search', '')
            category = request.args.get('category', 'All')
            status_filter = request.args.get('status', 'All')
            
            tl_tz = pytz.timezone('Asia/Dili')
            now_tl = datetime.now(tl_tz)
            
            # Parse dates atau default (30 hari terakhir)
            if not start_date_str or not end_date_str:
                end_date_tl = now_tl
                start_date_tl = end_date_tl - timedelta(days=30)
            else:
                try:
                    start_date_tl = datetime.strptime(start_date_str, '%Y-%m-%d')
                    end_date_tl = datetime.strptime(end_date_str, '%Y-%m-%d')
                    start_date_tl = tl_tz.localize(start_date_tl.replace(hour=0, minute=0, second=0))
                    end_date_tl = tl_tz.localize(end_date_tl.replace(hour=23, minute=59, second=59))
                except ValueError:
                    end_date_tl = now_tl
                    start_date_tl = end_date_tl - timedelta(days=30)
            
            app.logger.info(f"📊 STOCK REPORT ACCUMULATIVE")
            app.logger.info(f"📅 Periode: {start_date_tl.strftime('%d/%m/%Y')} - {end_date_tl.strftime('%d/%m/%Y')}")
            
            # ========== QUERY VARIANTS ==========
            query = ProductVariant.query.join(
                Product, ProductVariant.product_id == Product.id
            ).join(
                Category, Product.category_id == Category.id, isouter=True
            ).filter(
                Product.status == 'active'
            )
            
            # Apply filters
            if search:
                search_filter = f"%{search}%"
                query = query.filter(
                    (Product.name.ilike(search_filter)) |
                    (ProductVariant.name.ilike(search_filter)) |
                    (ProductVariant.sku.ilike(search_filter)) |
                    (Category.name.ilike(search_filter))
                )
            
            if category and category != 'All':
                query = query.filter(Category.name == category)
            
            # Get total count untuk pagination
            total_items = query.count()
            
            # Apply pagination
            offset = (page - 1) * per_page
            variants = query.order_by(Product.name, ProductVariant.name)\
                .offset(offset).limit(per_page).all()
            
            # ========== KONVERSI KE UTC UNTUK QUERY ==========
            start_date_utc = start_date_tl.astimezone(pytz.utc).replace(tzinfo=None)
            end_date_utc = end_date_tl.astimezone(pytz.utc).replace(tzinfo=None)
            
            # Untuk hitung beginning stock: tanggal SEBELUM start_date
            day_before_start = start_date_tl - timedelta(days=1)
            day_before_end = start_date_tl - timedelta(seconds=1)  # Sampai jam 23:59:59
            
            day_before_start_utc = day_before_start.astimezone(pytz.utc).replace(tzinfo=None)
            day_before_end_utc = day_before_end.astimezone(pytz.utc).replace(tzinfo=None)
            
            # ========== HITUNG STOCK UNTUK SETIAP VARIANT ==========
            report_data = []
            
            for variant in variants:
                app.logger.info(f"🔍 Processing variant: {variant.product.name} - {variant.name}")
                
                # =============================================
                # A. BEGINNING STOCK (Stock di AKHIR HARI SEBELUMNYA)
                # =============================================
                
                # 1. Hitung semua PO yang sudah APPROVED sampai akhir hari sebelumnya
                all_po_until_yesterday = PurchaseOrderItem.query.join(
                    PurchaseOrder, PurchaseOrderItem.purchase_order_id == PurchaseOrder.id
                ).filter(
                    PurchaseOrderItem.variant_id == variant.id,
                    PurchaseOrder.created_at <= day_before_end_utc,
                    PurchaseOrder.status.in_(['approved', 'fulfilled'])
                ).with_entities(
                    func.sum(PurchaseOrderItem.quantity).label('total_purchase')
                ).scalar() or 0
                
                # 2. Hitung semua Sales sampai akhir hari sebelumnya
                all_sales_until_yesterday = TransactionItem.query.join(
                    Transaction, TransactionItem.transaction_id == Transaction.id
                ).filter(
                    TransactionItem.variant_id == variant.id,
                    Transaction.created_at <= day_before_end_utc,
                    Transaction.status == 'completed'
                ).with_entities(
                    func.sum(TransactionItem.quantity).label('total_sales')
                ).scalar() or 0
                
                # 3. Hitung semua Stock Adjustments sampai akhir hari sebelumnya
                all_adjustments_until_yesterday = StockLog.query.filter(
                    StockLog.variant_id == variant.id,
                    StockLog.created_at <= day_before_end_utc
                ).with_entities(
                    func.sum(
                        case(
                            (StockLog.type == 'add', StockLog.amount),
                            (StockLog.type == 'reduce', -StockLog.amount),
                            (StockLog.type == 'adjust', StockLog.amount),
                            else_=0
                        )
                    ).label('total_adjustment')
                ).scalar() or 0
                
                # 4. Hitung beginning stock = Stock akhir hari sebelumnya
                beginning_stock = all_po_until_yesterday - all_sales_until_yesterday + all_adjustments_until_yesterday
                beginning_stock = max(beginning_stock, 0)  # Tidak boleh negatif
                
                app.logger.info(f"  📦 Beginning stock (akhir hari {day_before_start.strftime('%d/%m/%Y')}): {beginning_stock}")
                app.logger.info(f"    - Total PO sampai kemarin: {all_po_until_yesterday}")
                app.logger.info(f"    - Total Sales sampai kemarin: {all_sales_until_yesterday}")
                app.logger.info(f"    - Total Adjustments: {all_adjustments_until_yesterday}")
                
                # =============================================
                # B. PURCHASE ORDER DALAM PERIODE TANGGAL INI
                # =============================================
                po_in_period = PurchaseOrderItem.query.join(
                    PurchaseOrder, PurchaseOrderItem.purchase_order_id == PurchaseOrder.id
                ).filter(
                    PurchaseOrderItem.variant_id == variant.id,
                    PurchaseOrder.created_at.between(start_date_utc, end_date_utc),
                    PurchaseOrder.status.in_(['approved', 'fulfilled'])
                ).with_entities(
                    func.sum(PurchaseOrderItem.quantity).label('total_purchase')
                ).scalar() or 0
                
                # =============================================
                # C. SALES DALAM PERIODE TANGGAL INI
                # =============================================
                sales_in_period = TransactionItem.query.join(
                    Transaction, TransactionItem.transaction_id == Transaction.id
                ).filter(
                    TransactionItem.variant_id == variant.id,
                    Transaction.created_at.between(start_date_utc, end_date_utc),
                    Transaction.status == 'completed'
                ).with_entities(
                    func.sum(TransactionItem.quantity).label('total_sales')
                ).scalar() or 0
                
                # =============================================
                # D. STOCK ADJUSTMENTS DALAM PERIODE TANGGAL INI
                # =============================================
                adjustments_in_period = StockLog.query.filter(
                    StockLog.variant_id == variant.id,
                    StockLog.created_at.between(start_date_utc, end_date_utc)
                ).with_entities(
                    func.sum(
                        case(
                            (StockLog.type == 'add', StockLog.amount),
                            (StockLog.type == 'reduce', -StockLog.amount),
                            (StockLog.type == 'adjust', StockLog.amount),
                            else_=0
                        )
                    ).label('total_adjustment')
                ).scalar() or 0
                
                # =============================================
                # E. ENDING STOCK (calculated)
                # ending = beginning + po_in_period - sales_in_period + adjustments_in_period
                # =============================================
                calculated_ending = beginning_stock + po_in_period - sales_in_period + adjustments_in_period
                calculated_ending = max(calculated_ending, 0)  # Tidak boleh negatif
                
                # =============================================
                # F. CURRENT STOCK (real-time dari database)
                # =============================================
                current_stock = variant.stock or 0
                
                # =============================================
                # G. VALIDASI: ending harus sama dengan current_stock
                # =============================================
                variance = current_stock - calculated_ending
                
                # =============================================
                # H. STOCK STATUS
                # =============================================
                alert_at = variant.alert_at or 10
                
                if current_stock <= 0:
                    status = 'out_of_stock'
                    status_label = 'Out of Stock'
                elif current_stock <= alert_at:
                    status = 'low_stock'
                    status_label = 'Low Stock'
                else:
                    status = 'in_stock'
                    status_label = 'In Stock'
                
                # Apply status filter
                if status_filter != 'All' and status != status_filter:
                    continue
                
                # =============================================
                # I. BUILD REPORT ITEM
                # =============================================
                report_item = {
                    'product_id': variant.product_id,
                    'product_name': variant.product.name,
                    'variant_id': variant.id,
                    'variant_name': variant.name,
                    'sku': variant.sku or '',
                    'category': variant.product.category.name if variant.product.category else 'Uncategorized',
                    
                    # Stock calculations (AKUMULATIF)
                    'beginning': int(beginning_stock),               # Stock akhir hari sebelumnya
                    'purchase_order': int(po_in_period),             # PO dalam periode
                    'sales': int(-sales_in_period),                  # Sales dalam periode (negatif)
                    'adjustments': int(adjustments_in_period),       # Adjustments dalam periode
                    'ending_calculated': int(calculated_ending),     # beginning + po - sales + adjustments
                    'ending_actual': int(current_stock),             # Stock real-time di database
                    'current_stock': int(current_stock),
                    
                    # Stock availability (untuk tampilan)
                    'available_stock': int(current_stock),
                    
                    # Status
                    'status': status,
                    'status_label': status_label,
                    'alert_at': alert_at,
                    
                    # Validation
                    'stock_match': calculated_ending == current_stock,
                    'variance': variance,
                    'variance_percentage': f"{(variance/calculated_ending*100):.2f}%" if calculated_ending > 0 else "0%"
                }
                
                # Log detail untuk debugging
                app.logger.info(f"  📊 {variant.product.name} - {variant.name}:")
                app.logger.info(f"    Beginning: {beginning_stock}")
                app.logger.info(f"    PO (periode): {po_in_period}")
                app.logger.info(f"    Sales (periode): {sales_in_period}")
                app.logger.info(f"    Adjustments (periode): {adjustments_in_period}")
                app.logger.info(f"    Ending (calculated): {calculated_ending}")
                app.logger.info(f"    Current (real): {current_stock}")
                app.logger.info(f"    Variance: {variance}")
                
                report_data.append(report_item)
            
            # ========== CALCULATE SUMMARY ==========
            summary = {
                'total_items': len(report_data),
                'total_beginning': sum(item['beginning'] for item in report_data),
                'total_purchase': sum(item['purchase_order'] for item in report_data),
                'total_sales': abs(sum(item['sales'] for item in report_data)),  # absolute value
                'total_adjustments': sum(item['adjustments'] for item in report_data),
                'total_ending_calculated': sum(item['ending_calculated'] for item in report_data),
                'total_ending_actual': sum(item['ending_actual'] for item in report_data),
                'status_counts': {
                    'in_stock': len([i for i in report_data if i['status'] == 'in_stock']),
                    'low_stock': len([i for i in report_data if i['status'] == 'low_stock']),
                    'out_of_stock': len([i for i in report_data if i['status'] == 'out_of_stock'])
                },
                'variance_summary': {
                    'total_variance': sum(item['variance'] for item in report_data),
                    'matched_items': len([i for i in report_data if i['stock_match']]),
                    'mismatched_items': len([i for i in report_data if not i['stock_match']])
                }
            }
            
            # ========== PAGINATION INFO ==========
            total_pages = (total_items + per_page - 1) // per_page if per_page > 0 else 1
            
            pagination = {
                'current_page': page,
                'per_page': per_page,
                'total_items': total_items,
                'total_pages': total_pages,
                'has_prev': page > 1,
                'has_next': page < total_pages
            }
            
            app.logger.info("=" * 60)
            app.logger.info("📊 STOCK REPORT ACCUMULATIVE - SUMMARY")
            app.logger.info(f"Total Variants: {len(report_data)}")
            app.logger.info(f"Beginning Stock: {summary['total_beginning']}")
            app.logger.info(f"PO in Period: {summary['total_purchase']}")
            app.logger.info(f"Sales in Period: {summary['total_sales']}")
            app.logger.info(f"Ending (calculated): {summary['total_ending_calculated']}")
            app.logger.info(f"Ending (actual): {summary['total_ending_actual']}")
            app.logger.info(f"Variance: {summary['variance_summary']['total_variance']}")
            app.logger.info(f"Matched: {summary['variance_summary']['matched_items']}")
            app.logger.info(f"Mismatched: {summary['variance_summary']['mismatched_items']}")
            app.logger.info("=" * 60)
            
            return jsonify({
                'success': True,
                'data': {
                    'period': {
                        'start_date': start_date_tl.strftime('%Y-%m-%d'),
                        'end_date': end_date_tl.strftime('%Y-%m-%d'),
                        'timezone': 'Asia/Dili',
                        'note': 'Beginning stock = Stock akhir hari sebelumnya'
                    },
                    'summary': summary,
                    'items': report_data,
                    'pagination': pagination
                }
            })
            
        except Exception as e:
            import traceback
            app.logger.error(f"❌ ERROR in accumulative stock report: {str(e)}")
            app.logger.error(traceback.format_exc())
            return jsonify({
                'success': False,
                'message': f'Error generating stock report: {str(e)}'
            }), 500








    @app.route('/api/purchase-order/<int:po_id>/details')
    @login_required
    def get_purchase_order_details(po_id):
        """Get detailed purchase order information (TIMOR-LESTE TIMEZONE) - FIXED"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            # Query dengan eager loading yang benar
            purchase_order = PurchaseOrder.query.options(
                db.joinedload(PurchaseOrder.creator),
                db.joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.product)
            ).get_or_404(po_id)
            
            # Setup Timor-Leste timezone
            tl_tz = pytz.timezone('Asia/Dili')
            
            # Convert timestamps to Timor-Leste
            created_at_tl = None
            fulfilled_at_tl = None
            if purchase_order.created_at:
                created_at_tl = pytz.utc.localize(purchase_order.created_at).astimezone(tl_tz)
            if purchase_order.fulfilled_at:
                fulfilled_at_tl = pytz.utc.localize(purchase_order.fulfilled_at).astimezone(tl_tz)
            
            # Get all items dengan variant information yang benar
            items = []
            for po_item in purchase_order.items:
                product = po_item.product
                
                if not product:
                    # Skip jika product tidak ditemukan
                    continue
                
                # Get product name
                product_name = product.name if product else 'Unknown Product'
                
                # VARIANT HANDLING YANG BENAR
                variant_name = ''
                variant_sku = ''
                variant_id = po_item.variant_id  # Ini adalah key penting!
                
                # Jika ada variant_id, cari variant yang sesuai
                if variant_id:
                    variant = ProductVariant.query.get(variant_id)
                    if variant:
                        variant_name = variant.name or ''
                        variant_sku = variant.sku or ''
                        product_name = f"{product_name} - {variant_name}"
                    else:
                        # Jika variant tidak ditemukan, tetap gunakan product name
                        print(f"WARNING: Variant {variant_id} not found for PO Item {po_item.id}")
                else:
                    # Jika tidak ada variant_id, ini adalah main product
                    variant_name = 'Main Product'
                    variant_sku = product.sku if hasattr(product, 'sku') else ''
                
                items.append({
                    'id': po_item.id,
                    'product_id': po_item.product_id,
                    'product_name': product_name,
                    'variant_id': variant_id,
                    'variant_name': variant_name,
                    'sku': variant_sku,
                    'quantity': po_item.quantity,
                    'unit_price': float(po_item.unit_price) if po_item.unit_price else 0.0,
                    'total_price': float(po_item.total_price) if po_item.total_price else 0.0,
                    'received_quantity': po_item.received_quantity or 0
                })
            
            # Prepare response data
            po_data = {
                'id': purchase_order.id,
                'po_number': purchase_order.po_number,
                'outlet': purchase_order.outlet,
                'supplier': purchase_order.supplier,
                'status': purchase_order.status,
                'total_amount': float(purchase_order.total_amount) if purchase_order.total_amount else 0.0,
                'note': purchase_order.note or '',
                'created_at': created_at_tl.strftime('%Y-%m-%d %H:%M:%S') if created_at_tl else '',
                'created_at_tl': created_at_tl.strftime('%d/%m/%Y %H:%M') if created_at_tl else '',
                'fulfilled_at': fulfilled_at_tl.strftime('%Y-%m-%d %H:%M:%S') if fulfilled_at_tl else None,
                'fulfilled_at_tl': fulfilled_at_tl.strftime('%d/%m/%Y %H:%M') if fulfilled_at_tl else None,
                'creator_name': purchase_order.creator.username if purchase_order.creator else 'Unknown',
                'fulfilled_by': 'Unknown',  # Anda bisa menambahkan field ini di model
            }
            
            return jsonify({
                'success': True,
                'purchase_order': po_data,
                'items': items,
                'timezone': 'Asia/Dili (Timor-Leste)'
            })
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return jsonify({
                'success': False,
                'message': f'Error loading purchase order details: {str(e)}'
            }), 500
    
    
    
    @app.route('/api/purchase-order/<int:po_id>/cancel', methods=['POST'])
    @login_required
    def cancel_purchase_order(po_id):
        """Cancel a purchase order"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            purchase_order = PurchaseOrder.query.get_or_404(po_id)
            
            success, message = purchase_order.cancel(current_user.id)
            
            if success:
                return jsonify({
                    'success': True,
                    'message': message,
                    'status': purchase_order.status
                })
            else:
                return jsonify({'success': False, 'message': message}), 400
                
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    
    # ========== REPORT & SETTINGS ==========
    @app.route('/admin/report')
    @login_required
    def admin_report():
        """Sales Report"""
        if not current_user.is_admin():
            flash('Akses ditolak! Hanya administrator yang bisa mengakses.', 'danger')
            return redirect(url_for('cashier_dashboard'))
        
        return render_template('admin/report.html', user=current_user)
    
    # ========== CASH DRAWER ROUTES ==========
        # ========== CASH DRAWER ROUTES ==========
    @app.route('/admin/cashdrawer')
    @login_required
    def admin_cashdrawer():
        """Cash Drawer Management (TIMOR-LESTE TIMEZONE) dengan pagination"""
        if not current_user.is_admin():
            flash('Akses ditolak! Hanya administrator yang bisa mengakses.', 'danger')
            return redirect(url_for('cashier_dashboard'))
        
        # Setup Timor-Leste timezone
        tl_tz = pytz.timezone('Asia/Dili')
        now_tl = datetime.now(tl_tz)
        
        # Get current open drawer
        current_drawer = CashDrawer.query.filter_by(status='open').first()
        
        # Convert timestamps to Timor-Leste for display
        if current_drawer and current_drawer.opened_at:
            current_drawer.opened_at_tl = pytz.utc.localize(current_drawer.opened_at).astimezone(tl_tz)
        
        # Get today's date in Timor-Leste
        today_tl = now_tl.date()
        
        # Convert today to UTC for query
        today_start_tl = datetime.combine(today_tl, datetime.min.time())
        today_end_tl = datetime.combine(today_tl, datetime.max.time())
        today_start_utc = tl_tz.localize(today_start_tl).astimezone(pytz.utc)
        today_end_utc = tl_tz.localize(today_end_tl).astimezone(pytz.utc)
        
        # ========== PAGINATION PARAMETERS ==========
        # Cash Transactions pagination
        tx_page = request.args.get('page', 1, type=int)
        tx_per_page = request.args.get('per_page', 10, type=int)
        
        # Sales pagination
        sales_page = request.args.get('sales_page', 1, type=int)
        sales_per_page = request.args.get('sales_per_page', 10, type=int)
        
        # Items pagination
        items_page = request.args.get('items_page', 1, type=int)
        items_per_page = request.args.get('items_per_page', 10, type=int)
        
        # History pagination
        history_page = request.args.get('history_page', 1, type=int)
        history_per_page = request.args.get('history_per_page', 10, type=int)
        
        # ========== CASH TRANSACTIONS (PAGINATED) ==========
        cash_sales = db.session.query(func.sum(Transaction.total_amount)).filter(
            Transaction.created_at >= today_start_utc.replace(tzinfo=None),
            Transaction.created_at <= today_end_utc.replace(tzinfo=None),
            Transaction.payment_method == 'cash',
            Transaction.status == 'completed'
        ).scalar() or 0
        
        # Get cash drawer logs for today with pagination
        today_logs_query = CashDrawerLog.query.join(CashDrawer).filter(
            CashDrawerLog.created_at >= today_start_utc.replace(tzinfo=None),
            CashDrawerLog.created_at <= today_end_utc.replace(tzinfo=None)
        ).order_by(CashDrawerLog.created_at.desc())
        
        today_logs = today_logs_query.paginate(page=tx_page, per_page=tx_per_page, error_out=False)
        
        # Convert timestamps to Timor-Leste for display
        for log in today_logs.items:
            if log.created_at:
                log.created_at_tl = pytz.utc.localize(log.created_at).astimezone(tl_tz)
        
        # ========== TODAY'S SALES (PAGINATED) ==========
        # Get today's sales transactions with pagination
        today_sales_query = Transaction.query.filter(
            Transaction.created_at >= today_start_utc.replace(tzinfo=None),
            Transaction.created_at <= today_end_utc.replace(tzinfo=None),
            Transaction.status == 'completed',
            Transaction.payment_method == 'cash'
        ).order_by(Transaction.created_at.desc())
        
        today_sales = today_sales_query.paginate(page=sales_page, per_page=sales_per_page, error_out=False)
        
        # Convert timestamps to Timor-Leste for display and add item count
        for sale in today_sales.items:
            if sale.created_at:
                sale.created_at_tl = pytz.utc.localize(sale.created_at).astimezone(tl_tz)
            sale.item_count = TransactionItem.query.filter_by(transaction_id=sale.id).count()
        
        # ========== SOLD ITEMS (PAGINATED) ==========
        # Get sold items details with pagination
        sold_items_query = db.session.query(
            Product.name.label('product_name'),
            ProductVariant.name.label('variant_name'),
            ProductVariant.sku.label('sku'),
            func.sum(TransactionItem.quantity).label('total_quantity'),
            func.avg(TransactionItem.price).label('unit_price'),
            func.sum(TransactionItem.quantity * TransactionItem.price).label('total_revenue')
        ).join(
            TransactionItem, TransactionItem.product_id == Product.id
        ).outerjoin(
            ProductVariant, TransactionItem.variant_id == ProductVariant.id
        ).join(
            Transaction, TransactionItem.transaction_id == Transaction.id
        ).filter(
            Transaction.created_at >= today_start_utc.replace(tzinfo=None),
            Transaction.created_at <= today_end_utc.replace(tzinfo=None),
            Transaction.status == 'completed',
            Transaction.payment_method == 'cash'
        ).group_by(
            Product.name, ProductVariant.name, ProductVariant.sku
        ).order_by(
            func.sum(TransactionItem.quantity * TransactionItem.price).desc()
        )
        
        # Apply pagination manually for aggregated queries
        all_sold_items = sold_items_query.all()
        total_items = len(all_sold_items)
        
        # Calculate pagination
        start_idx = (items_page - 1) * items_per_page
        end_idx = start_idx + items_per_page
        paginated_items = all_sold_items[start_idx:end_idx]
        
        # Create custom pagination object
        class CustomPagination:
            def __init__(self, items, page, per_page, total):
                self.items = items
                self.page = page
                self.per_page = per_page
                self.total = total
                self.pages = (total + per_page - 1) // per_page
                self.has_prev = page > 1
                self.has_next = page < self.pages
                self.prev_num = page - 1 if page > 1 else None
                self.next_num = page + 1 if page < self.pages else None
                
            def iter_pages(self, left_edge=2, left_current=2, right_current=2, right_edge=2):
                last = 0
                for num in range(1, self.pages + 1):
                    if num <= left_edge or \
                    (num > self.page - left_current - 1 and num < self.page + right_current) or \
                    num > self.pages - right_edge:
                        if last + 1 != num:
                            yield None
                        yield num
                        last = num
        
        sold_items = CustomPagination(paginated_items, items_page, items_per_page, total_items)
        
        # ========== TOP PRODUCTS ==========
        top_products = db.session.query(
            Product.name.label('product_name'),
            func.sum(TransactionItem.quantity).label('total_quantity'),
            func.sum(TransactionItem.quantity * TransactionItem.price).label('total_revenue')
        ).join(
            TransactionItem, TransactionItem.product_id == Product.id
        ).join(
            Transaction, TransactionItem.transaction_id == Transaction.id
        ).filter(
            Transaction.created_at >= today_start_utc.replace(tzinfo=None),
            Transaction.created_at <= today_end_utc.replace(tzinfo=None),
            Transaction.status == 'completed',
            Transaction.payment_method == 'cash'
        ).group_by(
            Product.name
        ).order_by(
            func.sum(TransactionItem.quantity * TransactionItem.price).desc()
        ).limit(5).all()
        
        # ========== CALCULATE TOTALS ==========
        total_items_today = db.session.query(func.sum(TransactionItem.quantity)).join(
            Transaction, TransactionItem.transaction_id == Transaction.id
        ).filter(
            Transaction.created_at >= today_start_utc.replace(tzinfo=None),
            Transaction.created_at <= today_end_utc.replace(tzinfo=None),
            Transaction.status == 'completed',
            Transaction.payment_method == 'cash'
        ).scalar() or 0
        
        total_sales_today = db.session.query(func.sum(Transaction.total_amount)).filter(
            Transaction.created_at >= today_start_utc.replace(tzinfo=None),
            Transaction.created_at <= today_end_utc.replace(tzinfo=None),
            Transaction.status == 'completed',
            Transaction.payment_method == 'cash'
        ).scalar() or 0
        
        total_subtotal_today = db.session.query(func.sum(Transaction.subtotal)).filter(
            Transaction.created_at >= today_start_utc.replace(tzinfo=None),
            Transaction.created_at <= today_end_utc.replace(tzinfo=None),
            Transaction.status == 'completed',
            Transaction.payment_method == 'cash'
        ).scalar() or 0
        
        total_quantity_today = total_items_today
        total_revenue_today = total_sales_today
        
        # Calculate cash in/out for today
        cash_in_today = db.session.query(func.sum(CashDrawerLog.amount)).filter(
            CashDrawerLog.created_at >= today_start_utc.replace(tzinfo=None),
            CashDrawerLog.created_at <= today_end_utc.replace(tzinfo=None),
            CashDrawerLog.transaction_type == 'cash_in'
        ).scalar() or 0
        
        cash_out_today = db.session.query(func.sum(CashDrawerLog.amount)).filter(
            CashDrawerLog.created_at >= today_start_utc.replace(tzinfo=None),
            CashDrawerLog.created_at <= today_end_utc.replace(tzinfo=None),
            CashDrawerLog.transaction_type == 'cash_out'
        ).scalar() or 0
        
        # Count transactions
        cash_in_count = CashDrawerLog.query.filter(
            CashDrawerLog.created_at >= today_start_utc.replace(tzinfo=None),
            CashDrawerLog.created_at <= today_end_utc.replace(tzinfo=None),
            CashDrawerLog.transaction_type == 'cash_in'
        ).count()
        
        cash_out_count = CashDrawerLog.query.filter(
            CashDrawerLog.created_at >= today_start_utc.replace(tzinfo=None),
            CashDrawerLog.created_at <= today_end_utc.replace(tzinfo=None),
            CashDrawerLog.transaction_type == 'cash_out'
        ).count()
        
        # Calculate total cash flow
        total_cash_flow = cash_in_today - cash_out_today + cash_sales
        
        # Days in period (for average calculation)
        days_in_period = 1
        
        # Today's transaction count
        today_transactions_count = today_sales.total
        
        # ========== EXPECTED CASH ==========
        expected_cash = 0
        if current_drawer:
            expected_cash = current_drawer.opening_balance + cash_sales + cash_in_today - cash_out_today
        
        # ========== DRAWER HISTORY (PAGINATED) ==========
        drawer_history_query = CashDrawer.query.filter(
            CashDrawer.status.in_(['closed', 'reconciled'])
        ).order_by(CashDrawer.closed_at.desc())
        
        drawer_history = drawer_history_query.paginate(page=history_page, per_page=history_per_page, error_out=False)
        
        # Convert timestamps to Timor-Leste for display
        for drawer in drawer_history.items:
            if drawer.opened_at:
                drawer.opened_at_tl = pytz.utc.localize(drawer.opened_at).astimezone(tl_tz)
            if drawer.closed_at:
                drawer.closed_at_tl = pytz.utc.localize(drawer.closed_at).astimezone(tl_tz)
        
        # Get all cashiers for dropdown
        cashiers = User.query.filter_by(role='cashier').all()
        
        return render_template('admin/cashdrawer.html', 
                            user=current_user,
                            current_drawer=current_drawer,
                            cash_sales=cash_sales,
                            today_logs=today_logs,
                            cash_in_today=cash_in_today,
                            cash_out_today=cash_out_today,
                            cash_in_count=cash_in_count,
                            cash_out_count=cash_out_count,
                            expected_cash=expected_cash,
                            drawer_history=drawer_history,
                            cashiers=cashiers,
                            today=today_tl.strftime('%Y-%m-%d'),
                            
                            # Variabel untuk tab
                            today_sales=today_sales,
                            sold_items=sold_items,
                            top_products=top_products,
                            total_items_today=total_items_today,
                            total_sales_today=total_sales_today,
                            total_subtotal_today=total_subtotal_today,
                            total_quantity_today=total_quantity_today,
                            total_revenue_today=total_revenue_today,
                            total_cash_flow=total_cash_flow,
                            days_in_period=days_in_period,
                            today_transactions_count=today_transactions_count,
                            
                            # Timezone info
                            timezone='Timor-Leste (Asia/Dili)',
                            current_time=now_tl.strftime('%d/%m/%Y %H:%M:%S'))

    @app.route('/admin/cashdrawer/open', methods=['POST'])
    @login_required
    def open_cash_drawer():
        """Open a cash drawer"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            data = request.get_json()
            cashier_id = data.get('cashier_id')
            opening_balance = float(data.get('opening_balance', 2000000))
            drawer_number = data.get('drawer_number', '1')
            
            # Check if there's already an open drawer
            existing_open = CashDrawer.query.filter_by(status='open').first()
            if existing_open:
                return jsonify({
                    'success': False, 
                    'message': f'Drawer already open by {existing_open.cashier.username}'
                }), 400
            
            # Get cashier
            cashier = User.query.get(cashier_id)
            if not cashier:
                return jsonify({'success': False, 'message': 'Cashier not found'}), 404
            
            # Get current time in Timor-Leste, then convert to UTC for storage
            tl_tz = pytz.timezone('Asia/Dili')
            now_tl = datetime.now(tl_tz)
            now_utc = now_tl.astimezone(pytz.utc)
            
            # Create new cash drawer
            drawer = CashDrawer(
                drawer_number=drawer_number,
                cashier_id=cashier_id,
                opening_balance=opening_balance,
                status='open',
                opened_at=now_utc.replace(tzinfo=None)
            )
            db.session.add(drawer)
            db.session.flush()
            
            # Add opening log
            log = CashDrawerLog(
                cash_drawer_id=drawer.id,
                transaction_type='opening',
                amount=opening_balance,
                description='Opening balance',
                user_id=current_user.id,
                created_at=now_utc.replace(tzinfo=None)
            )
            db.session.add(log)
            
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Cash drawer opened successfully',
                'drawer': {
                    'id': drawer.id,
                    'drawer_number': drawer.drawer_number,
                    'cashier': cashier.username,
                    'opening_balance': drawer.opening_balance,
                    'opened_at': now_tl.strftime('%d/%m/%Y %H:%M:%S'),
                    'timezone': 'Timor-Leste (Asia/Dili)'
                }
            })
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': str(e)}), 500

    @app.route('/admin/cashdrawer/<int:drawer_id>/reconcile', methods=['POST'])
    @login_required
    def reconcile_cash_drawer(drawer_id):
        """Reconcile and close cash drawer (TIMOR-LESTE TIMEZONE)"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            drawer = CashDrawer.query.get_or_404(drawer_id)
            
            if drawer.status != 'open':
                return jsonify({'success': False, 'message': 'Drawer is not open'}), 400
            
            data = request.get_json()
            denominations = data.get('denominations', [])
            actual_cash = float(data.get('actual_cash', 0))
            notes = data.get('notes', '')
            
            # Setup Timor-Leste timezone
            tl_tz = pytz.timezone('Asia/Dili')
            
            # Get today's date in Timor-Leste
            now_tl = datetime.now(tl_tz)
            today_tl = now_tl.date()
            
            # Convert today to UTC for query
            today_start_tl = datetime.combine(today_tl, datetime.min.time())
            today_end_tl = datetime.combine(today_tl, datetime.max.time())
            today_start_utc = tl_tz.localize(today_start_tl).astimezone(pytz.utc)
            today_end_utc = tl_tz.localize(today_end_tl).astimezone(pytz.utc)
            
            # Cash sales today
            cash_sales = db.session.query(func.sum(Transaction.total_amount)).filter(
                Transaction.cashier_id == drawer.cashier_id,
                Transaction.created_at >= today_start_utc.replace(tzinfo=None),
                Transaction.created_at <= today_end_utc.replace(tzinfo=None),
                Transaction.payment_method == 'cash',
                Transaction.status == 'completed'
            ).scalar() or 0
            
            # Cash in/out today
            cash_in = db.session.query(func.sum(CashDrawerLog.amount)).filter(
                CashDrawerLog.cash_drawer_id == drawer.id,
                CashDrawerLog.created_at >= today_start_utc.replace(tzinfo=None),
                CashDrawerLog.created_at <= today_end_utc.replace(tzinfo=None),
                CashDrawerLog.transaction_type.in_(['cash_in', 'opening'])
            ).scalar() or 0
            
            cash_out = db.session.query(func.sum(CashDrawerLog.amount)).filter(
                CashDrawerLog.cash_drawer_id == drawer.id,
                CashDrawerLog.created_at >= today_start_utc.replace(tzinfo=None),
                CashDrawerLog.created_at <= today_end_utc.replace(tzinfo=None),
                CashDrawerLog.transaction_type == 'cash_out'
            ).scalar() or 0
            
            # Calculate expected cash
            expected_cash = drawer.opening_balance + cash_sales + cash_in - cash_out - drawer.opening_balance  # Subtract opening balance as it's already included in cash_in
            difference = actual_cash - expected_cash
            
            # Update drawer
            drawer.expected_cash = expected_cash
            drawer.actual_cash = actual_cash
            drawer.difference = difference
            drawer.cash_in = cash_in - drawer.opening_balance  # Remove opening balance from cash_in
            drawer.cash_out = cash_out
            drawer.notes = notes
            
            # Get current time in Timor-Leste, then convert to UTC for storage
            now_utc = now_tl.astimezone(pytz.utc)
            drawer.closed_at = now_utc.replace(tzinfo=None)
            
            if difference == 0:
                drawer.status = 'reconciled'
                status_message = 'Perfectly balanced'
            elif difference > 0:
                drawer.status = 'reconciled'
                status_message = f'Rp {difference:,.0f} overage'
            else:
                drawer.status = 'reconciled'
                status_message = f'Rp {abs(difference):,.0f} shortage'
            
            # Save denominations
            if denominations:
                for denom_data in denominations:
                    denom = CashDenomination(
                        cash_drawer_id=drawer.id,
                        denomination=int(denom_data['denomination']),
                        quantity=int(denom_data['quantity']),
                        total=int(denom_data['denomination']) * int(denom_data['quantity'])
                    )
                    db.session.add(denom)
            
            # Add reconciliation log
            log = CashDrawerLog(
                cash_drawer_id=drawer.id,
                transaction_type='reconciliation',
                amount=difference,
                description=f'Drawer reconciliation: {status_message}',
                user_id=current_user.id,
                created_at=now_utc.replace(tzinfo=None)
            )
            db.session.add(log)
            
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': f'Drawer reconciled successfully: {status_message}',
                'drawer': {
                    'expected_cash': expected_cash,
                    'actual_cash': actual_cash,
                    'difference': difference,
                    'status': drawer.status,
                    'closed_at': now_tl.strftime('%d/%m/%Y %H:%M:%S'),
                    'timezone': 'Timor-Leste (Asia/Dili)'
                }
            })
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': str(e)}), 500

    @app.route('/admin/cashdrawer/<int:drawer_id>/cash-in', methods=['POST'])
    @login_required
    def add_cash_in(drawer_id):
        """Add cash to drawer"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            drawer = CashDrawer.query.get_or_404(drawer_id)
            
            if drawer.status != 'open':
                return jsonify({'success': False, 'message': 'Drawer is not open'}), 400
            
            data = request.get_json()
            amount = float(data.get('amount', 0))
            description = data.get('description', 'Additional cash')
            
            if amount <= 0:
                return jsonify({'success': False, 'message': 'Amount must be greater than 0'}), 400
            
            # Get current time in Timor-Leste, then convert to UTC for storage
            tl_tz = pytz.timezone('Asia/Dili')
            now_tl = datetime.now(tl_tz)
            now_utc = now_tl.astimezone(pytz.utc)
            
            # Add cash in log
            log = CashDrawerLog(
                cash_drawer_id=drawer.id,
                transaction_type='cash_in',
                amount=amount,
                description=description,
                user_id=current_user.id,
                created_at=now_utc.replace(tzinfo=None)
            )
            db.session.add(log)
            
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Cash added successfully',
                'log': {
                    'amount': amount,
                    'description': description,
                    'created_at': now_tl.strftime('%H:%M'),
                    'timezone': 'Timor-Leste'
                }
            })
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': str(e)}), 500

    @app.route('/admin/cashdrawer/<int:drawer_id>/cash-out', methods=['POST'])
    @login_required
    def add_cash_out(drawer_id):
        """Remove cash from drawer"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            drawer = CashDrawer.query.get_or_404(drawer_id)
            
            if drawer.status != 'open':
                return jsonify({'success': False, 'message': 'Drawer is not open'}), 400
            
            data = request.get_json()
            amount = float(data.get('amount', 0))
            description = data.get('description', 'Cash withdrawal')
            
            if amount <= 0:
                return jsonify({'success': False, 'message': 'Amount must be greater than 0'}), 400
            
            # Get current time in Timor-Leste, then convert to UTC for storage
            tl_tz = pytz.timezone('Asia/Dili')
            now_tl = datetime.now(tl_tz)
            now_utc = now_tl.astimezone(pytz.utc)
            
            # Add cash out log
            log = CashDrawerLog(
                cash_drawer_id=drawer.id,
                transaction_type='cash_out',
                amount=amount,
                description=description,
                user_id=current_user.id,
                created_at=now_utc.replace(tzinfo=None)
            )
            db.session.add(log)
            
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Cash removed successfully',
                'log': {
                    'amount': amount,
                    'description': description,
                    'created_at': now_tl.strftime('%H:%M'),
                    'timezone': 'Timor-Leste'
                }
            })
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': str(e)}), 500

    @app.route('/admin/cashdrawer/<int:drawer_id>/details')
    @login_required
    def get_drawer_details(drawer_id):
        """Get detailed drawer information (TIMOR-LESTE TIMEZONE)"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            drawer = CashDrawer.query.get_or_404(drawer_id)
            
            # Setup Timor-Leste timezone
            tl_tz = pytz.timezone('Asia/Dili')
            
            # Convert timestamps to Timor-Leste
            opened_at_tl = None
            closed_at_tl = None
            if drawer.opened_at:
                opened_at_tl = pytz.utc.localize(drawer.opened_at).astimezone(tl_tz)
            if drawer.closed_at:
                closed_at_tl = pytz.utc.localize(drawer.closed_at).astimezone(tl_tz)
            
            # Get denominations
            denominations = CashDenomination.query.filter_by(cash_drawer_id=drawer.id).all()
            
            # Get all logs
            logs = CashDrawerLog.query.filter_by(cash_drawer_id=drawer.id)\
                .order_by(CashDrawerLog.created_at.desc()).all()
            
            # Convert log timestamps to Timor-Leste
            formatted_logs = []
            for l in logs:
                created_at_tl = None
                if l.created_at:
                    created_at_tl = pytz.utc.localize(l.created_at).astimezone(tl_tz)
                
                formatted_logs.append({
                    'transaction_type': l.transaction_type,
                    'amount': l.amount,
                    'description': l.description,
                    'user': l.user.username if l.user else 'System',
                    'created_at': created_at_tl.strftime('%H:%M') if created_at_tl else 'N/A',
                    'created_at_full': created_at_tl.strftime('%d/%m/%Y %H:%M:%S') if created_at_tl else 'N/A'
                })
            
            return jsonify({
                'success': True,
                'drawer': {
                    'id': drawer.id,
                    'drawer_number': drawer.drawer_number,
                    'cashier': drawer.cashier.username,
                    'opening_balance': drawer.opening_balance,
                    'expected_cash': drawer.expected_cash,
                    'actual_cash': drawer.actual_cash,
                    'difference': drawer.difference,
                    'cash_in': drawer.cash_in,
                    'cash_out': drawer.cash_out,
                    'status': drawer.status,
                    'notes': drawer.notes,
                    'opened_at': opened_at_tl.strftime('%Y-%m-%d %H:%M:%S') if opened_at_tl else None,
                    'opened_at_tl': opened_at_tl.strftime('%d/%m/%Y %H:%M') if opened_at_tl else None,
                    'closed_at': closed_at_tl.strftime('%Y-%m-%d %H:%M:%S') if closed_at_tl else None,
                    'closed_at_tl': closed_at_tl.strftime('%d/%m/%Y %H:%M') if closed_at_tl else None
                },
                'denominations': [
                    {
                        'denomination': d.denomination,
                        'quantity': d.quantity,
                        'total': d.total
                    }
                    for d in denominations
                ],
                'logs': formatted_logs,
                'timezone': 'Asia/Dili (Timor-Leste)'
            })
            
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500

    @app.route('/admin/cashdrawer/history')
    @login_required
    def get_drawer_history():
        """Get cash drawer history (TIMOR-LESTE TIMEZONE)"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            page = request.args.get('page', 1, type=int)
            per_page = 10
            
            history = CashDrawer.query.filter(
                CashDrawer.status.in_(['closed', 'reconciled'])
            ).order_by(CashDrawer.closed_at.desc()).paginate(page=page, per_page=per_page)
            
            # Setup Timor-Leste timezone
            tl_tz = pytz.timezone('Asia/Dili')
            
            formatted_history = []
            for h in history.items:
                opened_at_tl = None
                closed_at_tl = None
                if h.opened_at:
                    opened_at_tl = pytz.utc.localize(h.opened_at).astimezone(tl_tz)
                if h.closed_at:
                    closed_at_tl = pytz.utc.localize(h.closed_at).astimezone(tl_tz)
                
                formatted_history.append({
                    'id': h.id,
                    'date': closed_at_tl.strftime('%Y-%m-%d') if closed_at_tl else (opened_at_tl.strftime('%Y-%m-%d') if opened_at_tl else 'N/A'),
                    'date_tl': closed_at_tl.strftime('%d/%m/%Y') if closed_at_tl else (opened_at_tl.strftime('%d/%m/%Y') if opened_at_tl else 'N/A'),
                    'cashier': h.cashier.username,
                    'opening_balance': h.opening_balance,
                    'expected_cash': h.expected_cash,
                    'actual_cash': h.actual_cash,
                    'difference': h.difference,
                    'status': h.status,
                    'notes': h.notes
                })
            
            return jsonify({
                'success': True,
                'history': formatted_history,
                'total_pages': history.pages,
                'current_page': history.page,
                'total_items': history.total,
                'timezone': 'Asia/Dili (Timor-Leste)'
            })
            
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500

    @app.route('/admin/cashdrawer/transactions/today')
    @login_required
    def get_today_transactions():
        """Get today's cash drawer transactions (TIMOR-LESTE TIMEZONE)"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            # Setup Timor-Leste timezone
            tl_tz = pytz.timezone('Asia/Dili')
            now_tl = datetime.now(tl_tz)
            today_tl = now_tl.date()
            
            # Convert today to UTC for query
            today_start_tl = datetime.combine(today_tl, datetime.min.time())
            today_end_tl = datetime.combine(today_tl, datetime.max.time())
            today_start_utc = tl_tz.localize(today_start_tl).astimezone(pytz.utc)
            today_end_utc = tl_tz.localize(today_end_tl).astimezone(pytz.utc)
            
            # Get cash transactions for today
            cash_transactions = Transaction.query.filter(
                Transaction.created_at >= today_start_utc.replace(tzinfo=None),
                Transaction.created_at <= today_end_utc.replace(tzinfo=None),
                Transaction.payment_method == 'cash',
                Transaction.status == 'completed'
            ).order_by(Transaction.created_at.desc()).all()
            
            # Get cash drawer logs for today
            cash_drawer_logs = CashDrawerLog.query.filter(
                CashDrawerLog.created_at >= today_start_utc.replace(tzinfo=None),
                CashDrawerLog.created_at <= today_end_utc.replace(tzinfo=None)
            ).order_by(CashDrawerLog.created_at.desc()).all()
            
            # Combine and format transactions
            all_transactions = []
            
            # Add cash sales
            for transaction in cash_transactions:
                tx_time_tl = None
                if transaction.created_at:
                    tx_time_tl = pytz.utc.localize(transaction.created_at).astimezone(tl_tz)
                
                all_transactions.append({
                    'time': tx_time_tl.strftime('%H:%M') if tx_time_tl else 'N/A',
                    'type': 'sale',
                    'description': f"TRX-{transaction.transaction_code}",
                    'amount': transaction.total_amount,
                    'user': transaction.cashier.username
                })
            
            # Add cash drawer logs
            for log in cash_drawer_logs:
                log_time_tl = None
                if log.created_at:
                    log_time_tl = pytz.utc.localize(log.created_at).astimezone(tl_tz)
                
                all_transactions.append({
                    'time': log_time_tl.strftime('%H:%M') if log_time_tl else 'N/A',
                    'type': log.transaction_type,
                    'description': log.description,
                    'amount': log.amount,
                    'user': log.user.username if log.user else 'System'
                })
            
            # Sort by time descending
            all_transactions.sort(key=lambda x: x['time'], reverse=True)
            
            return jsonify({
                'success': True,
                'transactions': all_transactions[:10],  # Return top 10
                'timezone': 'Asia/Dili (Timor-Leste)',
                'date': today_tl.strftime('%d/%m/%Y')
            })
            
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    

    # ========== PURCHASE ORDER ACTIONS ==========
    @app.route('/api/purchase-order/<int:po_id>/approve', methods=['POST'])
    @login_required
    def approve_purchase_order(po_id):
        """Approve a purchase order and update stock"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            purchase_order = PurchaseOrder.query.get_or_404(po_id)
            
            success, message = purchase_order.approve(current_user.id)
            
            if success:
                # Get Timor-Leste time for display
                tl_tz = pytz.timezone('Asia/Dili')
                fulfilled_at_tl = None
                if purchase_order.fulfilled_at:
                    fulfilled_at_tl = pytz.utc.localize(purchase_order.fulfilled_at).astimezone(tl_tz)
                
                return jsonify({
                    'success': True,
                    'message': message,
                    'status': purchase_order.status,
                    'fulfilled_at': fulfilled_at_tl.strftime('%Y-%m-%d %H:%M:%S') if fulfilled_at_tl else None,
                    'fulfilled_at_tl': fulfilled_at_tl.strftime('%d/%m/%Y %H:%M') if fulfilled_at_tl else None
                })
            else:
                return jsonify({'success': False, 'message': message}), 400
                
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500

    @app.route('/api/purchase-order/<int:po_id>/fulfill', methods=['POST'])
    @login_required
    def fulfill_purchase_order(po_id):
        """Mark purchase order as fulfilled"""
        if not current_user.is_admin():
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        try:
            purchase_order = PurchaseOrder.query.get_or_404(po_id)
            
            success, message = purchase_order.mark_as_fulfilled(current_user.id)
            
            if success:
                # Get Timor-Leste time for display
                tl_tz = pytz.timezone('Asia/Dili')
                fulfilled_at_tl = None
                if purchase_order.fulfilled_at:
                    fulfilled_at_tl = pytz.utc.localize(purchase_order.fulfilled_at).astimezone(tl_tz)
                
                return jsonify({
                    'success': True,
                    'message': message,
                    'status': purchase_order.status,
                    'fulfilled_at_tl': fulfilled_at_tl.strftime('%d/%m/%Y %H:%M') if fulfilled_at_tl else None
                })
            else:
                return jsonify({'success': False, 'message': message}), 400
                
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
        
        
            
    @app.route('/admin/inventory/purchase/<int:po_id>/print')
    @login_required
    def print_purchase_order(po_id):
        """Generate printable purchase order (TIMOR-LESTE TIMEZONE) - FIXED"""
        if not current_user.is_admin():
            flash('Access denied!', 'danger')
            return redirect(url_for('admin_inventory_purchase'))
        
        # Query dengan eager loading
        purchase_order = PurchaseOrder.query.options(
            db.joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.product)
        ).get_or_404(po_id)
        
        # Setup Timor-Leste timezone
        tl_tz = pytz.timezone('Asia/Dili')
        
        # Convert timestamps to Timor-Leste
        created_at_tl = None
        fulfilled_at_tl = None
        if purchase_order.created_at:
            created_at_tl = pytz.utc.localize(purchase_order.created_at).astimezone(tl_tz)
        if purchase_order.fulfilled_at:
            fulfilled_at_tl = pytz.utc.localize(purchase_order.fulfilled_at).astimezone(tl_tz)
        
        # Prepare data for printing
        po_data = {
            'po_number': purchase_order.po_number,
            'outlet': purchase_order.outlet,
            'supplier': purchase_order.supplier,
            'status': purchase_order.status,
            'total_amount': float(purchase_order.total_amount) if purchase_order.total_amount else 0.0,
            'note': purchase_order.note,
            'created_at': created_at_tl.strftime('%Y-%m-%d %H:%M:%S') if created_at_tl else '',
            'created_at_tl': created_at_tl.strftime('%d/%m/%Y %H:%M') if created_at_tl else '',
            'fulfilled_at': fulfilled_at_tl.strftime('%Y-%m-%d %H:%M:%S') if fulfilled_at_tl else None,
            'fulfilled_at_tl': fulfilled_at_tl.strftime('%d/%m/%Y %H:%M') if fulfilled_at_tl else None,
            'creator': purchase_order.creator.username if purchase_order.creator else 'Unknown',
            'order_items': []
        }
        
        # Process items dengan variant information yang benar
        if purchase_order.items:
            for item in purchase_order.items:
                product = item.product
                
                product_name = 'Unknown Product'
                variant_name = ''
                sku = 'N/A'
                
                if product:
                    product_name = product.name
                    
                    # Cek apakah ada variant_id
                    if item.variant_id:
                        variant = ProductVariant.query.get(item.variant_id)
                        if variant:
                            variant_name = variant.name if variant.name else 'Default'
                            sku = variant.sku if variant.sku else 'N/A'
                            product_name = f"{product_name} - {variant_name}"
                    else:
                        # Main product tanpa variant
                        variant_name = 'Main Product'
                        sku = product.sku if hasattr(product, 'sku') else 'N/A'
                
                # Pastikan harga ada
                unit_price = float(item.unit_price) if item.unit_price is not None else 0.0
                total_price = float(item.total_price) if item.total_price is not None else 0.0
                
                # Jika total_price 0 tapi ada unit_price dan quantity, hitung ulang
                if total_price == 0 and unit_price > 0 and item.quantity:
                    total_price = unit_price * int(item.quantity)
                
                po_data['order_items'].append({
                    'product_name': product_name,
                    'variant_name': variant_name,
                    'sku': sku,
                    'quantity': int(item.quantity) if item.quantity else 0,
                    'unit_price': unit_price,
                    'total_price': total_price
                })
        
        return render_template('admin/inventory/purchase/print_po.html', 
                            po=po_data, 
                            user=current_user,
                            timezone='Timor-Leste (Asia/Dili)',
                            current_time=datetime.now(tl_tz).strftime('%d/%m/%Y %H:%M:%S'))



    
    @app.route('/admin/setting')
    @login_required
    def admin_setting():
        """System Settings"""
        if not current_user.is_admin():
            flash('Akses ditolak! Hanya administrator yang bisa mengakses.', 'danger')
            return redirect(url_for('cashier_dashboard'))
        
        return render_template('admin/setting.html', user=current_user)