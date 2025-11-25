from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from ..extensions import db
from ..models import Product, Service, Employee, Order, OrderItem
from werkzeug.exceptions import Forbidden, BadRequest

admin_api = Blueprint('admin_api', __name__, url_prefix='/api/admin')

def require_admin():
    """Return None if ok, otherwise return a Flask response tuple (json, status)."""
    if not current_user.is_authenticated or getattr(current_user, 'role', None) != 'admin':
        return jsonify({'error': 'forbidden'}), 403
    return None

# -----------------------
# Products CRUD
# -----------------------
@admin_api.route('/products', methods=['GET'])
@login_required
def products_list():
    err = require_admin()
    if err: return err
    products = Product.query.order_by(Product.created_at.desc()).all()
    data = [{
        'id': p.id, 'sku': p.sku, 'name': p.name, 'description': p.description,
        'price': float(p.price) if p.price is not None else 0.0, 'stock': p.stock,
        'image_url': p.image_url or ''
    } for p in products]
    return jsonify(data)

@admin_api.route('/products', methods=['POST'])
@login_required
def products_create():
    err = require_admin()
    if err: return err
    data = request.json or {}
    if not data.get('name') or 'price' not in data:
        raise BadRequest("Missing required fields: name and price")
    p = Product(
        name=data.get('name'),
        sku=data.get('sku'),
        description=data.get('description'),
        price=data.get('price') or 0,
        stock=data.get('stock') or 0,
        image_url=data.get('image_url') or ''
    )
    db.session.add(p)
    db.session.commit()
    return jsonify({'ok': True, 'id': p.id}), 201

@admin_api.route('/products/<int:pid>', methods=['GET'])
@login_required
def products_get(pid):
    err = require_admin()
    if err: return err
    p = Product.query.get_or_404(pid)
    return jsonify({
        'id': p.id, 'sku': p.sku, 'name': p.name, 'description': p.description,
        'price': float(p.price) if p.price is not None else 0.0, 'stock': p.stock,
        'image_url': p.image_url or ''
    })

@admin_api.route('/products/<int:pid>', methods=['PUT'])
@login_required
def products_update(pid):
    err = require_admin()
    if err: return err
    p = Product.query.get_or_404(pid)
    data = request.json or {}
    p.name = data.get('name', p.name)
    p.sku = data.get('sku', p.sku)
    p.description = data.get('description', p.description)
    p.price = data.get('price', p.price)
    p.stock = data.get('stock', p.stock)
    p.image_url = data.get('image_url', p.image_url)
    db.session.commit()
    return jsonify({'ok': True})

@admin_api.route('/products/<int:pid>', methods=['DELETE'])
@login_required
def products_delete(pid):
    err = require_admin()
    if err: return err
    p = Product.query.get_or_404(pid)
    db.session.delete(p)
    db.session.commit()
    return jsonify({'ok': True})

# -----------------------
# Services CRUD
# -----------------------
@admin_api.route('/services', methods=['GET'])
@login_required
def services_list():
    err = require_admin()
    if err: return err
    services = Service.query.order_by(Service.created_at.desc()).all()
    data = [{
        'id': s.id, 'name': s.name, 'description': s.description,
        'price': float(s.price) if s.price is not None else 0.0,
        'duration_minutes': s.duration_minutes
    } for s in services]
    return jsonify(data)

@admin_api.route('/services', methods=['POST'])
@login_required
def services_create():
    err = require_admin()
    if err: return err
    data = request.json or {}
    if not data.get('name') or 'price' not in data:
        raise BadRequest("Missing required fields: name and price")
    s = Service(
        name=data.get('name'),
        description=data.get('description'),
        price=data.get('price') or 0,
        duration_minutes=data.get('duration_minutes') or 0
    )
    db.session.add(s)
    db.session.commit()
    return jsonify({'ok': True, 'id': s.id}), 201

@admin_api.route('/services/<int:sid>', methods=['PUT'])
@login_required
def services_update(sid):
    err = require_admin()
    if err: return err
    s = Service.query.get_or_404(sid)
    data = request.json or {}
    s.name = data.get('name', s.name)
    s.description = data.get('description', s.description)
    s.price = data.get('price', s.price)
    s.duration_minutes = data.get('duration_minutes', s.duration_minutes)
    db.session.commit()
    return jsonify({'ok': True})

@admin_api.route('/services/<int:sid>', methods=['DELETE'])
@login_required
def services_delete(sid):
    err = require_admin()
    if err: return err
    s = Service.query.get_or_404(sid)
    db.session.delete(s)
    db.session.commit()
    return jsonify({'ok': True})

# -----------------------
# Employees CRUD
# -----------------------
@admin_api.route('/employees', methods=['GET'])
@login_required
def employees_list():
    err = require_admin()
    if err: return err
    emps = Employee.query.order_by(Employee.created_at.desc()).all()
    data = [{'id': e.id, 'name': e.name, 'position': e.position, 'phone': e.phone, 'hired_date': e.hired_date.isoformat() if e.hired_date else None, 'notes': e.notes} for e in emps]
    return jsonify(data)

@admin_api.route('/employees', methods=['POST'])
@login_required
def employees_create():
    err = require_admin()
    if err: return err
    data = request.json or {}
    if not data.get('name'):
        raise BadRequest("Missing required field: name")
    e = Employee(
        name=data.get('name'),
        position=data.get('position'),
        phone=data.get('phone'),
        notes=data.get('notes')
    )
    # optional: parse hired_date if provided
    if data.get('hired_date'):
        try:
            from datetime import date
            e.hired_date = date.fromisoformat(data.get('hired_date'))
        except Exception:
            pass
    db.session.add(e)
    db.session.commit()
    return jsonify({'ok': True, 'id': e.id}), 201

@admin_api.route('/employees/<int:eid>', methods=['PUT'])
@login_required
def employees_update(eid):
    err = require_admin()
    if err: return err
    e = Employee.query.get_or_404(eid)
    data = request.json or {}
    e.name = data.get('name', e.name)
    e.position = data.get('position', e.position)
    e.phone = data.get('phone', e.phone)
    e.notes = data.get('notes', e.notes)
    db.session.commit()
    return jsonify({'ok': True})

@admin_api.route('/employees/<int:eid>', methods=['DELETE'])
@login_required
def employees_delete(eid):
    err = require_admin()
    if err: return err
    e = Employee.query.get_or_404(eid)
    db.session.delete(e)
    db.session.commit()
    return jsonify({'ok': True})

# -----------------------
# Orders (list & update status)
# -----------------------
@admin_api.route('/orders', methods=['GET'])
@login_required
def orders_list():
    err = require_admin()
    if err: return err
    orders = Order.query.order_by(Order.created_at.desc()).all()
    out = []
    for o in orders:
        items = []
        for it in o.items:
            items.append({
                'id': it.id,
                'item_type': it.item_type,
                'item_id': it.item_id,
                'qty': it.qty,
                'price': float(it.price)
            })
        out.append({
            'id': o.id,
            'user_id': o.user_id,
            'total_amount': float(o.total_amount),
            'status': o.status,
            'note': o.note,
            'created_at': o.created_at.isoformat(),
            'items': items
        })
    return jsonify(out)

@admin_api.route('/orders/<int:oid>', methods=['PUT'])
@login_required
def orders_update(oid):
    err = require_admin()
    if err: return err
    o = Order.query.get_or_404(oid)
    data = request.json or {}
    new_status = data.get('status')
    if new_status and new_status in ('pending', 'paid', 'completed', 'cancelled'):
        o.status = new_status
        db.session.commit()
        return jsonify({'ok': True})
    return jsonify({'error': 'invalid status'}), 400
