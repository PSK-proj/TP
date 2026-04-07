from __future__ import annotations

from flask import Flask

from routes.public import public_bp
from settings import load_settings


def create_app() -> Flask:
    settings = load_settings()
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["SECRET_KEY"] = settings.secret_key
    app.register_blueprint(public_bp)
    return app


if __name__ == "__main__":
    cfg = load_settings()
    create_app().run(host=cfg.app_host, port=cfg.app_port, debug=True)
