"""Recipe Box API — BE104 course skeleton."""

from typing import Optional

from flask import Flask, jsonify

from .config import DevelopmentConfig, ProductionConfig, TestingConfig
from . import models  # noqa: F401  (registers User/Recipe so create_all() sees them)
from .extensions import cache, db, limiter, migrate
from .routes.auth import auth_bp
from .routes.recipes import recipes_bp

CONFIGS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def create_app(config_name: str = "development", test_config: Optional[dict] = None):
    app = Flask(__name__)

    # pick the right class by name and load it
    try:
        config_class = CONFIGS[config_name]
    except KeyError:
        raise ValueError(f"unknown config name: {config_name!r}")
    app.config.from_object(config_class)
    if test_config:
        app.config.update(test_config)  # per-run overrides, e.g. a temp DATABASE

    db.init_app(app)  # Flask-SQLAlchemy reads SQLALCHEMY_DATABASE_URI from config
    migrate.init_app(app, db, render_as_batch=True)  # batch mode: SQLite can't ALTER tables in place
    cache.init_app(app)  # reads CACHE_TYPE / CACHE_DEFAULT_TIMEOUT from config
    limiter.init_app(app)  # reads RATELIMIT_* from config (in-memory storage)

    @app.get("/")
    def hello():
        return jsonify({"message": "Recipe Box API", "recipes": "/recipes"})

    app.register_blueprint(auth_bp)  # no prefix: /register, /login
    app.register_blueprint(recipes_bp, url_prefix="/recipes")

    return app