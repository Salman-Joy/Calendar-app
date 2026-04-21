from flask import Flask

from app.routes.health import health_bp
from app.routes.integration import integration_bp
from app.routes.manual import manual_bp
from app.routes.slots import slots_bp


def register_blueprints(app: Flask) -> None:
    app.register_blueprint(health_bp)
    app.register_blueprint(integration_bp, url_prefix="/api/v1/integration")
    app.register_blueprint(manual_bp, url_prefix="/api/v1/manual")
    app.register_blueprint(slots_bp, url_prefix="/api/v1")
