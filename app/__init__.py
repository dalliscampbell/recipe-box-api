"""Recipe Box API — BE104 course skeleton."""

from flask import Flask, jsonify

from .config import DevelopmentConfig, ProductionConfig, TestingConfig
from .db import close_db, init_db
from .routes.auth import auth_bp
from .routes.recipes import recipes_bp

CONFIGS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def create_app(config_name: str = "development"):
    app = Flask(__name__)

    # pick the right class by name and load it
    try:
        config_class = CONFIGS[config_name]
    except KeyError:
        raise ValueError(f"unknown config name: {config_name!r}")
    app.config.from_object(config_class)

    init_db(app)  # make sure the tables exist in the configured database

    app.teardown_appcontext(close_db)

    @app.get("/")
    def hello():
        return jsonify({"message": "Recipe Box API", "recipes": "/recipes"})

    app.register_blueprint(auth_bp)  # no prefix: /register, /login
    app.register_blueprint(recipes_bp, url_prefix="/recipes")

    return app