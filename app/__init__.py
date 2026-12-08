import os
from datetime import timedelta

from flask import Flask, jsonify, render_template
from flask_login import LoginManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import text

from config import Config
from .extensions import db
from .models import User

login_manager = LoginManager()
csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address, default_limits=[], storage_uri="memory://")


def create_app(test_config=None):
    app = Flask(__name__)
    os.makedirs(app.instance_path, exist_ok=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    app.config.setdefault("PERMANENT_SESSION_LIFETIME", timedelta(hours=12))
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"

    from .routes.auth import auth_bp
    from .routes.main import main_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    @app.get("/healthz")
    def health_check():
        """Readiness check verifies access to the configured database."""
        try:
            with db.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return jsonify(status="ok", database="ok"), 200
        except SQLAlchemyError:
            app.logger.exception("Health check could not access the configured database")
            return jsonify(status="unavailable", database="unavailable"), 503

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (ValueError, SQLAlchemyError):
            return None

    @app.errorhandler(400)
    def bad_request(error):
        return render_template("error.html", code=400, message="The request could not be validated. Refresh and try again."), 400

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404, message="That page could not be found."), 404

    @app.errorhandler(429)
    def too_many(error):
        return render_template("error.html", code=429, message="Too many requests. Please wait a minute and try again."), 429

    @app.errorhandler(SQLAlchemyError)
    def database_error(error):
        db.session.rollback()
        app.logger.exception("Database request failed")
        return render_template("error.html", code=503, message="The database is temporarily unavailable. Check the configured database URL and service, then try again."), 503

    @app.cli.command("init-db")
    def init_db_command():
        """Create tables in the configured SQLite or PostgreSQL database."""
        try:
            with app.app_context():
                db.create_all()
            print("Database tables created successfully.")
        except Exception as exc:
            raise SystemExit(f"Database initialization failed: {exc}\nCheck DATABASE_URL and ensure the database is reachable and writable.")

    @app.cli.command("check-db")
    def check_db_command():
        """Verify access to the configured database."""
        try:
            with db.engine.connect() as connection:
                connection.exec_driver_sql("SELECT 1")
            print("Database connection OK.")
        except Exception as exc:
            raise SystemExit(f"Database connection failed: {exc}")

    return app
