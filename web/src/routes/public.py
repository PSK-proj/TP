from __future__ import annotations

"""Public routes available without authentication."""

from flask import render_template

from db import get_connection
from routes import public_bp


@public_bp.get("/")
def home():
    """Render home page with basic counters."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM users")
            user_count = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM tickets")
            ticket_count = cur.fetchone()[0]

    return render_template(
        "index.html",
        user_count=user_count,
        ticket_count=ticket_count,
    )


@public_bp.get("/health")
def health():
    """Return health status for service checks."""
    return {"status": "ok"}
