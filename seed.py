# seed.py
from app import create_app
from app.extensions import db
from app.models import User, Employee, Product, Service
from werkzeug.security import generate_password_hash

app = create_app()
with app.app_context():
    db.drop_all()
    db.create_all()

    admin = User(username='admin', email='admin@example.com', role='admin')
    admin.password_hash = generate_password_hash('admin123')
    buyer = User(username='buyer1', email='buyer1@example.com', role='buyer')
    buyer.password_hash = generate_password_hash('buyer123')
    db.session.add_all([admin, buyer])

    e1 = Employee(name='Siti', position='Operator', phone='081234567890')
    e2 = Employee(name='Budi', position='Kasir', phone='081298765432')
    db.session.add_all([e1, e2])

    p1 = Product(name='Kertas A4 70gsm', sku='A4-70', description='Pak isi 500 lembar', price=55000.00, stock=20, color_options='White,Yellow,Blue,Pink')
    p2 = Product(name='Tinta Printer Black', sku='INK-B', description='Tinta kompatibel', price=75000.00, stock=10, color_options='Black')
    p3 = Product(name='Marker Permanent', sku='MRK-P', description='Marker permanen berbagai warna', price=15000.00, stock=15, color_options='Red,Blue,Green,Black,Yellow')
    p4 = Product(name='Ink Cartridge Color', sku='INK-C', description='Cartridge tinta warna', price=120000.00, stock=8, color_options='Cyan,Magenta,Yellow,Black')
    p5 = Product(name='Paper Cardboard', sku='CRD-B', description='Kardus tebal untuk kemasan', price=25000.00, stock=12, color_options='Brown,White,Gray')
    db.session.add_all([p1, p2, p3, p4, p5])

    s1 = Service(name='Fotokopi A4 B/W', description='Fotokopi hitam putih per lembar', price=500.00, duration_minutes=0)
    s2 = Service(name='Print Color A4', description='Print color per lembar', price=2000.00, duration_minutes=0)
    db.session.add_all([s1, s2])

    db.session.commit()
    print("Seed selesai — data dibuat di file data.db")
