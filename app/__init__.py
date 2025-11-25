# app/__init__.py
import os
from flask import Flask, session
from datetime import datetime
from flask_cors import CORS


def create_app():
    base_dir = os.path.dirname(__file__)
    templates_path = os.path.join(base_dir, "templates")
    static_path = os.path.join(base_dir, "static")

    app = Flask(__name__, template_folder=templates_path, static_folder=static_path)

    # config
    try:
        app.config.from_object("config.Config")
    except Exception:
        pass

    # init extensions
    from .extensions import db, login_manager
    from flask_migrate import Migrate
    db.init_app(app)
    login_manager.init_app(app)
    # initialize migrations
    Migrate(app, db)

    CORS(app, resources={r"/api/*": {"origins": ["http://localhost:5173", "http://localhost:5174"]}}, supports_credentials=True)

    # recommended: default login view
    login_manager.login_view = "shop.login"

    # register user_loader (must import User after db is available)
    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return User.query.get(int(user_id))
        except Exception:
            return None

    # register blueprints
    from .api.routes import api_bp
    from .api.admin_routes import admin_api
    from .shop.routes import shop_bp
    from .admin.routes import admin_bp

    app.register_blueprint(api_bp)
    app.register_blueprint(admin_api)
    app.register_blueprint(shop_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def inject_globals():
        try:
            cart_count = len(session.get('cart', []))
        except Exception:
            cart_count = 0
        return {
            'cart_count': cart_count,
            'current_year': datetime.now().year,
        }

    return app
