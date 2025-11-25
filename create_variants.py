from app import create_app
from app.extensions import db
from app.models import Product, ProductVariant

app = create_app()
with app.app_context():
    products = Product.query.all()
    for p in products:
        colors = p.color_options.split(',') if p.color_options else []
        for c in colors:
            variant = ProductVariant(product_id=p.id, color=c.strip(), stock=10)
            db.session.add(variant)
    db.session.commit()
    print("Variants created")
