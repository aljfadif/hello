import os

from dotenv import load_dotenv
from flask import Flask
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()


def create_app():
    """Application factory."""
    load_dotenv()

    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object("config.Config")

    # Ensure upload directory exists
    upload_folder = app.config.get("UPLOAD_FOLDER")
    if upload_folder and not os.path.exists(upload_folder):
        os.makedirs(upload_folder, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)

    from .routes.auth import auth_bp
    from .routes.admin import admin_bp
    from .routes.logistics import logistics_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(logistics_bp, url_prefix="/logistics")

    @app.cli.command("init-db")
    def init_db():
        """CLI helper for local development."""
        from .models import seed_admin

        db.create_all()
        seed_admin()
        print("Database initialized.")

    return app

