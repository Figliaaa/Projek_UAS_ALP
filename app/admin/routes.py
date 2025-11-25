from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user, login_user, logout_user
from ..models import Product, Service, Employee, Order, OrderItem, User, ProductVariant
from ..extensions import db
from sqlalchemy import or_
from datetime import date
import json
from datetime import datetime
from ..models import PaymentToken, Cart, CartItem

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def require_admin():
    if not current_user.is_authenticated or current_user.role != 'admin':
        flash('Access denied')
        return redirect(url_for('admin.login'))

@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter(or_(User.username == username, User.email == username)).first()
        if user and user.check_password(password) and user.role == 'admin':
            login_user(user)
            return redirect(url_for('admin.dashboard'))
        flash('Invalid credentials')
    return render_template('auth/login.html')

@admin_bp.route('/')
@login_required
def dashboard():
    if require_admin(): return
    products_count = Product.query.count()
    services_count = Service.query.count()
    orders_count = Order.query.count()
    employees_count = Employee.query.count()
    return render_template('admin/dashboard.html', products_count=products_count, services_count=services_count, orders_count=orders_count, employees_count=employees_count)

@admin_bp.route('/products')
@login_required
def products():
    if require_admin(): return
    products = Product.query.order_by(Product.created_at.desc()).all()
    return render_template('admin/products_list.html', products=products)

@admin_bp.route('/products/new', methods=['GET', 'POST'])
@login_required
def product_new():
    if require_admin(): return
    if request.method == 'POST':
        name = request.form.get('name')
        sku = request.form.get('sku')
        description = request.form.get('description')
        price = request.form.get('price')
        stock = request.form.get('stock')
        image_url = request.form.get('image_url')
        p = Product(name=name, sku=sku, description=description, price=price, stock=stock, image_url=image_url)
        db.session.add(p)
        db.session.flush()  # Get the product ID
        if request.form.get('has_colors'):
            colors = request.form.getlist('colors[]')
            stocks = request.form.getlist('stocks[]')
            for color, stock in zip(colors, stocks):
                if color.strip():
                    variant = ProductVariant(product_id=p.id, color=color.strip(), stock=int(stock))
                    db.session.add(variant)
        db.session.commit()
        flash('Product created')
        return redirect(url_for('admin.products'))
    return render_template('admin/product_form.html')

@admin_bp.route('/products/<int:pid>/edit', methods=['GET', 'POST'])
@login_required
def product_edit(pid):
    if require_admin(): return
    p = Product.query.get_or_404(pid)
    if request.method == 'POST':
        p.name = request.form.get('name')
        p.sku = request.form.get('sku')
        p.description = request.form.get('description')
        p.price = request.form.get('price')
        p.stock = request.form.get('stock')
        p.image_url = request.form.get('image_url')
        # Delete existing variants
        ProductVariant.query.filter_by(product_id=p.id).delete()
        if request.form.get('has_colors'):
            colors = request.form.getlist('colors[]')
            stocks = request.form.getlist('stocks[]')
            for color, stock in zip(colors, stocks):
                if color.strip():
                    variant = ProductVariant(product_id=p.id, color=color.strip(), stock=int(stock))
                    db.session.add(variant)
        db.session.commit()
        flash('Product updated')
        return redirect(url_for('admin.products'))
    return render_template('admin/product_form.html', product=p)

@admin_bp.route('/products/<int:pid>/delete', methods=['POST'])
@login_required
def product_delete(pid):
    if require_admin(): return
    p = Product.query.get_or_404(pid)
    db.session.delete(p)
    db.session.commit()
    flash('Product deleted')
    return redirect(url_for('admin.products'))

@admin_bp.route('/services')
@login_required
def services():
    if require_admin(): return
    services = Service.query.order_by(Service.created_at.desc()).all()
    return render_template('admin/services_list.html', services=services)

@admin_bp.route('/services/new', methods=['GET', 'POST'])
@login_required
def service_new():
    if require_admin(): return
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        price = request.form.get('price')
        duration_minutes = request.form.get('duration_minutes')
        s = Service(name=name, description=description, price=price, duration_minutes=duration_minutes)
        db.session.add(s)
        db.session.commit()
        flash('Service created')
        return redirect(url_for('admin.services'))
    return render_template('admin/service_form.html')

@admin_bp.route('/services/<int:sid>/edit', methods=['GET', 'POST'])
@login_required
def service_edit(sid):
    if require_admin(): return
    s = Service.query.get_or_404(sid)
    if request.method == 'POST':
        s.name = request.form.get('name')
        s.description = request.form.get('description')
        s.price = request.form.get('price')
        s.duration_minutes = request.form.get('duration_minutes')
        db.session.commit()
        flash('Service updated')
        return redirect(url_for('admin.services'))
    return render_template('admin/service_form.html', service=s)

@admin_bp.route('/services/<int:sid>/delete', methods=['POST'])
@login_required
def service_delete(sid):
    if require_admin(): return
    s = Service.query.get_or_404(sid)
    db.session.delete(s)
    db.session.commit()
    flash('Service deleted')
    return redirect(url_for('admin.services'))

@admin_bp.route('/employees')
@login_required
def employees():
    if require_admin(): return
    employees = Employee.query.order_by(Employee.created_at.desc()).all()
    return render_template('admin/employees_list.html', employees=employees)

@admin_bp.route('/employees/new', methods=['GET', 'POST'])
@login_required
def employee_new():
    if require_admin(): return
    if request.method == 'POST':
        name = request.form.get('name')
        position = request.form.get('position')
        phone = request.form.get('phone')
        notes = request.form.get('notes')
        e = Employee(name=name, position=position, phone=phone, notes=notes)
        db.session.add(e)
        db.session.commit()
        flash('Employee created')
        return redirect(url_for('admin.employees'))
    return render_template('admin/employee_form.html')

@admin_bp.route('/employees/<int:eid>/edit', methods=['GET', 'POST'])
@login_required
def employee_edit(eid):
    if require_admin(): return
    e = Employee.query.get_or_404(eid)
    if request.method == 'POST':
        e.name = request.form.get('name')
        e.position = request.form.get('position')
        e.phone = request.form.get('phone')
        e.notes = request.form.get('notes')
        db.session.commit()
        flash('Employee updated')
        return redirect(url_for('admin.employees'))
    return render_template('admin/employee_form.html', employee=e)

@admin_bp.route('/employees/<int:eid>/delete', methods=['POST'])
@login_required
def employee_delete(eid):
    if require_admin(): return
    e = Employee.query.get_or_404(eid)
    db.session.delete(e)
    db.session.commit()
    flash('Employee deleted')
    return redirect(url_for('admin.employees'))

@admin_bp.route('/orders')
@login_required
def orders():
    if require_admin(): return
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders_list.html', orders=orders)


@admin_bp.route('/payments')
@login_required
def payments():
    if require_admin(): return
    # show pending (not paid and not expired) tokens
    now = datetime.utcnow()
    tokens = PaymentToken.query.filter(PaymentToken.paid == False, PaymentToken.expires_at > now).order_by(PaymentToken.created_at.desc()).all()
    return render_template('admin/payments_list.html', tokens=tokens)


@admin_bp.route('/payments/<token>/confirm', methods=['POST'])
@login_required
def payment_confirm(token):
    if require_admin(): return
    pt = PaymentToken.query.filter_by(token=token).first_or_404()
    if pt.paid:
        flash('Already paid')
        return redirect(url_for('admin.payments'))
    if pt.expires_at and pt.expires_at < datetime.utcnow():
        flash('Token expired')
        return redirect(url_for('admin.payments'))
    try:
        user_id = pt.user_id
        try:
            cart_items = json.loads(pt.cart_json)
        except Exception:
            cart_items = []
        total = float(pt.total_amount)
        order = Order(user_id=user_id, total_amount=total, note='Paid via QR (admin confirmed)', status='paid')
        db.session.add(order)
        db.session.flush()
        for item in cart_items:
            qty = item.get('qty', 1)
            oi = OrderItem(
                order_id=order.id,
                item_type=item['type'],
                item_id=item['id'],
                qty=qty,
                price=item.get('price'),
                employee_id=item.get('employee_id'),
                color=item.get('color')
            )
            db.session.add(oi)
            if item['type'] == 'product':
                if item.get('color'):
                    variant = ProductVariant.query.filter_by(product_id=item['id'], color=item['color']).first()
                    if variant:
                        variant.stock -= qty
                        db.session.add(variant)
                else:
                    product = Product.query.get(item['id'])
                    if product:
                        product.stock -= qty
                        db.session.add(product)

        pt.paid = True
        # clear persisted cart items for the payer
        try:
            cart_record = Cart.query.filter_by(user_id=user_id).first()
            if cart_record:
                CartItem.query.filter_by(cart_id=cart_record.id).delete()
        except Exception:
            pass

        db.session.commit()
        flash('Payment confirmed')
    except Exception as e:
        db.session.rollback()
        flash('Error confirming payment: ' + str(e))
    return redirect(url_for('admin.payments'))

@admin_bp.route('/orders/<int:oid>/status', methods=['POST'])
@login_required
def order_status(oid):
    if require_admin(): return
    o = Order.query.get_or_404(oid)
    status = request.form.get('status')
    if status in ('pending', 'paid', 'completed', 'cancelled'):
        o.status = status
        db.session.commit()
        flash('Order status updated')
    return redirect(url_for('admin.orders'))

@admin_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('admin.login'))
