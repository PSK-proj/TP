"""Blueprint registry for all web modules."""

from flask import Blueprint

public_bp = Blueprint("public", __name__)
auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
tickets_bp = Blueprint("tickets", __name__, url_prefix="/tickets")
integrations_bp = Blueprint("integrations", __name__, url_prefix="/integrations")
imports_bp = Blueprint("imports", __name__, url_prefix="/imports")
backups_bp = Blueprint("backups", __name__, url_prefix="/backups")
admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
