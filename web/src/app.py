from __future__ import annotations

from flask import Flask

from auth_state import current_user
from routes.auth import auth_bp
from routes.backups import backups_bp
from routes.integrations import integrations_bp
from routes.imports import imports_bp
from routes.public import public_bp
from routes.tickets import tickets_bp
from settings import load_settings


def create_app() -> Flask:
    settings = load_settings()
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["SECRET_KEY"] = settings.secret_key
    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(tickets_bp)
    app.register_blueprint(integrations_bp)
    app.register_blueprint(imports_bp)
    app.register_blueprint(backups_bp)

    @app.context_processor
    def inject_user():
        return {"current_user": current_user()}

    return app


if __name__ == "__main__":
    cfg = load_settings()
    create_app().run(host=cfg.app_host, port=cfg.app_port, debug=True)
