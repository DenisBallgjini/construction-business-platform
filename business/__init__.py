import os
import secrets
from datetime import timedelta
from pathlib import Path

import click
from alembic import command
from alembic.config import Config
from flask import Flask, abort, render_template, request, url_for
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import LoginManager
from flask_wtf import CSRFProtect
from werkzeug.security import generate_password_hash

from .catalogue import seed
from .models import Admin, budgets, categories, db, statuses

root = Path(__file__).resolve().parents[1]
limiter = Limiter(
    key_func=get_remote_address, storage_uri=os.getenv("LIMITER_URI", "memory://")
)
login = LoginManager()
login.login_view = "admin.signin"


@login.user_loader
def load(token):
    return Admin.query.filter_by(token=token).first()


def create_app(config=None):
    instance = Path(os.environ.get("INSTANCE_DIR", root / "instance")).resolve()
    app = Flask(
        __name__,
        static_folder=str(root / "static"),
        template_folder=str(root / "templates"),
        instance_path=str(instance),
    )
    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY"),
        SQLALCHEMY_DATABASE_URI="sqlite:///partners.sqlite",
        MAX_CONTENT_LENGTH=12 * 1024 * 1024,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("HTTPS") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=45),
        BASE_URL=os.getenv("BASE_URL", "").rstrip("/"),
        DEMO=os.getenv("DEMO", "1") == "1",
        UPLOAD_DIR=instance / "photos",
    )
    app.config.update(config or {})
    if not app.secret_key:
        if os.getenv("PRODUCTION") == "1":
            raise RuntimeError("Set SECRET_KEY in production")
        app.secret_key = secrets.token_hex(32)
    Path(app.config["UPLOAD_DIR"]).mkdir(mode=0o700, parents=True, exist_ok=True)
    db.init_app(app)
    login.init_app(app)
    limiter.init_app(app)
    CSRFProtect(app)
    from .admin import admin
    from .public import site

    app.register_blueprint(site)
    app.register_blueprint(admin)

    @app.before_request
    def block_preview_staff():
        if app.config.get("PREVIEW") and request.blueprint == "admin":
            abort(404)

    def photo(name, small=False):
        file = ("small-" if small else "") + name
        return (
            url_for("site.upload", name=file)
            if name.startswith("u-")
            else url_for("static", filename="photos/" + file)
        )

    app.jinja_env.globals.update(
        photo=photo, categories=categories, statuses=statuses, budgets=budgets
    )

    @app.after_request
    def headers(r):
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["Content-Security-Policy"] = (
            "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; object-src 'none'"
        )
        r.headers["Referrer-Policy"] = "same-origin"
        if r.mimetype == "text/html":
            r.headers["Cache-Control"] = "no-store"
        return r

    def error(e):
        return render_template("error.html", code=e.code), e.code

    for code in (400, 403, 404, 405, 413, 429, 500):
        app.register_error_handler(code, error)

    @app.cli.command("upgrade")
    def upgrade():
        cfg = Config()
        cfg.set_main_option("script_location", str(root / "migrations"))
        with db.engine.begin() as conn:
            cfg.attributes["connection"] = conn
            command.upgrade(cfg, "head")

    @app.cli.command("seed")
    def populate():
        from .models import Project

        if Project.query.first():
            raise click.ClickException("Portfolio already populated")
        seed()

    @app.cli.command("set-admin")
    @click.password_option()
    def password(password):
        if not 12 <= len(password) <= 1024:
            raise click.ClickException("Use 12 to 1024 characters.")
        user = db.session.get(Admin, 1) or Admin(id=1)
        user.password = generate_password_hash(password)
        user.token = secrets.token_urlsafe(32)
        db.session.add(user)
        db.session.commit()

    return app
