from __future__ import annotations

"""Administrative dashboard and audit log routes."""

from flask import render_template, request

from auth_state import role_required
from db import get_connection
from routes import admin_bp

PAGE_SIZE = 15


def _parse_page(raw_value: str | None) -> int:
    try:
        value = int(raw_value or "1")
    except ValueError:
        return 1
    return 1 if value < 1 else value


@admin_bp.get("/")
@role_required("admin")
def dashboard():
    """Render main administrative dashboard with key counters."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM tickets WHERE status = 'open'")
            open_count = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM tickets WHERE status = 'in_progress'")
            in_progress_count = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM tickets WHERE status = 'resolved'")
            resolved_count = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM integration_logs")
            integration_count = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM backup_jobs")
            backup_count = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM audit_logs")
            audit_count = cur.fetchone()[0]

    return render_template(
        "admin/dashboard.html",
        open_count=open_count,
        in_progress_count=in_progress_count,
        resolved_count=resolved_count,
        integration_count=integration_count,
        backup_count=backup_count,
        audit_count=audit_count,
    )


@admin_bp.get("/audit")
@role_required("admin")
def audit_logs():
    """Render centralized administrative audit events."""
    page = _parse_page(request.args.get("page"))
    action_filter = request.args.get("action", "").strip()
    offset = (page - 1) * PAGE_SIZE

    where_sql = ""
    params: list[object] = []
    if action_filter:
        where_sql = "WHERE a.action ILIKE %s"
        params.append(f"%{action_filter}%")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT COUNT(*)
                FROM audit_logs a
                {where_sql}
                """,
                tuple(params),
            )
            total_count = cur.fetchone()[0]

            cur.execute(
                f"""
                SELECT a.id, u.email, a.action, a.target_type, a.target_id, a.details, a.created_at
                FROM audit_logs a
                JOIN users u ON u.id = a.actor_id
                {where_sql}
                ORDER BY a.id DESC
                LIMIT %s OFFSET %s
                """,
                tuple([*params, PAGE_SIZE, offset]),
            )
            rows = cur.fetchall()

    has_prev = page > 1
    has_next = page * PAGE_SIZE < total_count
    logs = [
        {
            "id": row[0],
            "actor_email": row[1],
            "action": row[2],
            "target_type": row[3],
            "target_id": row[4],
            "details": row[5],
            "created_at": row[6],
        }
        for row in rows
    ]
    return render_template(
        "admin/audit.html",
        logs=logs,
        action_filter=action_filter,
        page=page,
        has_prev=has_prev,
        has_next=has_next,
    )
