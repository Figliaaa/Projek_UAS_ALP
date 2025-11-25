from flask import Blueprint, jsonify, request
from ..models import Product, Service, User, Order, OrderItem
from ..extensions import db
from flask_login import login_required, current_user, login_user, logout_user
from sqlalchemy import or_

api_bp = Blueprint('api', __name__, url_prefix='/api')


@api_bp.route('/products', methods=['GET'])
def api_products():
    products = Product.query.order_by(Product.created_at.desc()).all()
    data = [{
        'id': p.id,
        'sku': p.sku,
        'name': p.name,
        'description': p.description,
        'price': float(p.price) if p.price is not None else 0,
        'stock': p.stock,
        'image_url': p.image_url or ''
    } for p in products]
    return jsonify(data)

@api_bp.route('/products/<int:product_id>', methods=['GET'])
def api_product_detail(product_id):
    p = Product.query.get_or_404(product_id)
    return jsonify({
        'id': p.id,
        'sku': p.sku,
        'name': p.name,
        'description': p.description,
        'price': float(p.price) if p.price is not None else 0,
        'stock': p.stock,
        'image_url': p.image_url or ''
    })

# Simple register/login endpoints that return JSON and use flask-login for session
@api_bp.route('/auth/register', methods=['POST'])
def api_register():
    data = request.json or {}
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    if not username or not email or not password:
        return jsonify({'error': 'missing fields'}), 400
    if User.query.filter(or_(User.username == username, User.email == email)).first():
        return jsonify({'error': 'user exists'}), 400
    u = User(username=username, email=email)
    u.set_password(password)
    db.session.add(u)
    db.session.commit()
    return jsonify({'ok': True, 'id': u.id})

@api_bp.route('/auth/login', methods=['POST'])
def api_login():
    data = request.json or {}
    username = data.get('username')
    password = data.get('password')
    if not username or not password:
        return jsonify({'error': 'missing fields'}), 400
    user = User.query.filter(or_(User.username == username, User.email == username)).first()
    if not user or not user.check_password(password):
        return jsonify({'error': 'invalid credentials'}), 401
    login_user(user)
    return jsonify({'ok': True, 'id': user.id, 'role': user.role, 'username': user.username})

@api_bp.route('/auth/logout', methods=['POST'])
@login_required
def api_logout():
    logout_user()
    return jsonify({'ok': True})

@api_bp.route('/auth/me', methods=['GET'])
@login_required
def api_me():
    return jsonify({'id': current_user.id, 'role': current_user.role, 'username': current_user.username})

@api_bp.route('/services', methods=['GET'])
def api_services():
    services = Service.query.order_by(Service.created_at.desc()).all()
    data = [{
        'id': s.id,
        'name': s.name,
        'description': s.description,
        'price': float(s.price) if s.price is not None else 0,
        'duration_minutes': s.duration_minutes
    } for s in services]
    return jsonify(data)

@api_bp.route('/orders', methods=['POST'])
@login_required
def api_create_order():
    data = request.json or {}
    items = data.get('items', [])
    note = data.get('note', '')
    if not items:
        return jsonify({'error': 'no items'}), 400

    total = sum(float(item['price']) for item in items)
    order = Order(user_id=current_user.id, total_amount=total, note=note)
    db.session.add(order)
    db.session.flush()  # to get order.id

    for item in items:
        oi = OrderItem(
            order_id=order.id,
            item_type=item['item_type'],
            item_id=item['item_id'],
            qty=item['qty'],
            price=item['price']
        )
        db.session.add(oi)

    db.session.commit()
    return jsonify({'ok': True, 'order_id': order.id}), 201
