from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from flask_login import login_required, current_user, login_user, logout_user
from ..models import Product, Service, User, Order, OrderItem, ProductVariant, Employee, Cart, CartItem, PaymentToken
import uuid
import io
import qrcode
from flask import send_file
from ..extensions import db
from sqlalchemy import or_
import json

shop_bp = Blueprint('shop', __name__)

from datetime import datetime, timedelta

@shop_bp.route('/')
def index():
    products = Product.query.order_by(Product.created_at.desc()).limit(10).all()
    return render_template('shop/index.html', products=products, is_authenticated=current_user.is_authenticated)

@shop_bp.route('/products/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template('shop/product_detail.html', product=product)

@shop_bp.route('/services')
def services():
    services = Service.query.order_by(Service.created_at.desc()).all()
    employees = Employee.query.order_by(Employee.name).all()
    return render_template('shop/services.html', services=services, employees=employees)

@shop_bp.route('/cart', methods=['GET', 'POST', 'DELETE', 'PUT'])
@login_required
def cart():
    if request.method == 'POST':
        item = request.json
        qty = item.get('qty', 1)
        stock = item.get('stock', 0)
        cart = session.get('cart', [])
        # Check if item already in cart (match by id/type and color/employee)
        existing = next((i for i in cart if i['id'] == item['id'] and i['type'] == item['type'] and i.get('color') == item.get('color') and i.get('employee_id') == item.get('employee_id')), None)

        # For products we enforce stock; for services, stock is not used
        if item.get('type') == 'product':
            if existing:
                if existing['qty'] + qty > stock:
                    return jsonify({'error': 'Not enough stock'}), 400
                existing['qty'] += qty
            else:
                if qty > stock:
                    return jsonify({'error': 'Not enough stock'}), 400
                cart.append(item)
        else:
            # service or other types: simply add/merge quantity, keep employee_id
            if existing:
                existing['qty'] += qty
            else:
                cart.append(item)

        session['cart'] = cart
        return jsonify({'ok': True})
    elif request.method == 'PUT':
        index = request.json.get('index')
        qty = request.json.get('qty')
        cart = session.get('cart', [])
        if 0 <= index < len(cart):
            item = cart[index]
            # only enforce stock for products
            if item.get('type') == 'product':
                stock = item.get('stock', 0)
                if qty > stock:
                    return jsonify({'error': 'Not enough stock'}), 400
            cart[index]['qty'] = qty
            session['cart'] = cart
        return jsonify({'ok': True})
    elif request.method == 'DELETE':
        index = request.json.get('index')
        cart = session.get('cart', [])
        if 0 <= index < len(cart):
            cart.pop(index)
            session['cart'] = cart
        return jsonify({'ok': True})
    cart_items = session.get('cart', [])
    total = sum(float(item.get('price', 0)) * item.get('qty', 1) for item in cart_items)
    return render_template('shop/cart.html', cart=cart_items, total=total)

@shop_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart_items = session.get('cart', [])
    if request.method == 'POST':
        note = request.form.get('note', '')
        if not cart_items:
            flash('Your cart is empty')
            return redirect(url_for('shop.cart'))
        # Create order
        total = sum(float(item['price']) * item.get('qty', 1) for item in cart_items)
        order = Order(user_id=current_user.id, total_amount=total, note=note, status='paid')
        db.session.add(order)
        db.session.flush()
        for item in cart_items:
            qty = item.get('qty', 1)
            oi = OrderItem(
                order_id=order.id,
                item_type=item['type'],
                item_id=item['id'],
                qty=qty,
                price=item['price'],
                employee_id=item.get('employee_id'),
                color=item.get('color')
            )
            db.session.add(oi)
            # Decrease stock for products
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
        db.session.commit()
        session.pop('cart', None)  # Clear session cart
        flash('Order placed successfully!')
        return redirect(url_for('shop.index'))
    total = sum(float(item['price']) * item.get('qty', 1) for item in cart_items)
    return render_template('shop/checkout.html', cart=cart_items, total=total)


@shop_bp.route('/checkout/generate_qr', methods=['POST'])
@login_required
def generate_qr():
    cart_items = session.get('cart', [])
    if not cart_items:
        return jsonify({'error':'Cart empty'}), 400
    total = sum(float(item['price']) * item.get('qty', 1) for item in cart_items)
    token = str(uuid.uuid4())
    # Try to find a persistent cart for this user
    cart_record = Cart.query.filter_by(user_id=current_user.id).first()
    expires = datetime.utcnow() + timedelta(minutes=30)
    pt = PaymentToken(
        token=token,
        user_id=current_user.id,
        cart_id=cart_record.id if cart_record else None,
        cart_json=json.dumps(cart_items),
        total_amount=total,
        paid=False,
        expires_at=expires
    )
    db.session.add(pt)
    db.session.commit()
    return jsonify({'ok':True,'token':token,'pay_url': url_for('shop.pay', token=token, _external=True)})


@shop_bp.route('/checkout/qr/<token>')
def qr_image(token):
    entry = PaymentToken.query.filter_by(token=token).first()
    if not entry:
        return ('Not found'), 404
    # expired?
    if entry.expires_at and entry.expires_at < datetime.utcnow():
        return ('Expired'), 410
    pay_url = url_for('shop.pay', token=token, _external=True)
    qr = qrcode.QRCode(box_size=6, border=2)
    qr.add_data(pay_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return send_file(buf, mimetype='image/png')


@shop_bp.route('/pay/<token>', methods=['GET'])
def pay(token):
    entry = PaymentToken.query.filter_by(token=token).first()
    if not entry:
        return 'Payment not found', 404
    if entry.expires_at and entry.expires_at < datetime.utcnow():
        return 'Payment expired', 410
    # Pass parsed cart for rendering
    try:
        entry_cart = json.loads(entry.cart_json)
    except Exception:
        entry_cart = []
    return render_template('pay.html', token=token, entry=entry, entry_cart=entry_cart)


@shop_bp.route('/pay/<token>/confirm', methods=['POST'])
def pay_confirm(token):
    # Only staff/admin can confirm payments
    if not current_user.is_authenticated or getattr(current_user, 'role', None) != 'admin':
        return jsonify({'error':'forbidden'}), 403

    pt = PaymentToken.query.filter_by(token=token).first()
    if not pt:
        return jsonify({'error':'Not found'}), 404
    if pt.paid:
        if request.is_json:
            return jsonify({'ok':True,'message':'Already paid'})
        flash('Payment already confirmed')
        return redirect(url_for('shop.index'))

    # Check expiry
    if pt.expires_at and pt.expires_at < datetime.utcnow():
        return jsonify({'error':'expired'}), 410

    try:
        user_id = pt.user_id
        try:
            cart_items = json.loads(pt.cart_json)
        except Exception:
            cart_items = []
        total = float(pt.total_amount)
        # Create order on behalf of stored user
        order = Order(user_id=user_id, total_amount=total, note='Paid via QR (staff confirmed)', status='paid')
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
            # Decrease stock for products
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

        # mark token paid
        pt.paid = True

        # Clear persisted cart for the payer if it exists
        try:
            cart_record = Cart.query.filter_by(user_id=user_id).first()
            if cart_record:
                # remove items
                CartItem.query.filter_by(cart_id=cart_record.id).delete()
                db.session.add(cart_record)
        except Exception:
            pass

        db.session.commit()
        if request.is_json:
            return jsonify({'ok':True})
        flash('Payment confirmed and order created')
        return redirect(url_for('shop.index'))
    except Exception as e:
        db.session.rollback()
        if request.is_json:
            return jsonify({'error':str(e)}), 500
        flash('Payment failed: ' + str(e))
        return redirect(url_for('shop.index'))

@shop_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter(or_(User.username == username, User.email == username)).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('shop.index'))
        flash('Invalid credentials')
    return render_template('auth/login.html')

@shop_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        if User.query.filter(or_(User.username == username, User.email == email)).first():
            flash('User already exists')
            return redirect(url_for('shop.register'))
        u = User(username=username, email=email)
        u.set_password(password)
        db.session.add(u)
        db.session.commit()
        flash('Registration successful! Please login.')
        return redirect(url_for('shop.login'))
    return render_template('auth/register.html')

@shop_bp.route('/logout')
@login_required
def logout():
    session.pop('cart', None)  # Clear cart on logout
    logout_user()
    return redirect(url_for('shop.index'))
