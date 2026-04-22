from flask import Flask
from flask_cors import CORS

from app.config import Settings
from app.db import init_db
from app.errors import register_error_handlers
from app.routes import register_blueprints


def create_app() -> Flask:
    app = Flask(__name__)
    settings = Settings.from_env()
    app.config["SETTINGS"] = settings

    CORS(app, resources={r"/api/*": {"origins": settings.cors_origins}})

    register_error_handlers(app)
    init_db(app)
    register_blueprints(app)

    return app
