from __future__ import annotations

"""Integration routes for fetching external URLs and showing logs."""

import requests
from flask import flash, render_template, request

from audit_log import log_admin_action
from auth_state import current_user, role_required
from db import get_connection
from routes import integrations_bp

PAGE_SIZE = 15


def _parse_page(raw_value: str | None) -> int:
    try:
        value = int(raw_value or "1")
    except ValueError:
        return 1
    return 1 if value < 1 else value


@integrations_bp.route("/fetch", methods=["GET", "POST"])
@role_required("admin")
def fetch_url():
    """Fetch target URL and store response snippet in integration logs."""
    user = current_user()
    if not user:
        raise RuntimeError("Missing authenticated user context.")

    target_url = ""
    status_code = None
    response_snippet = ""
    error_text = ""
    if request.method == "POST":
        target_url = request.form.get("target_url", "").strip()
        if not target_url:
            flash("Podaj URL.")
            return render_template(
                "integrations/fetch.html",
                target_url=target_url,
                status_code=status_code,
                response_snippet=response_snippet,
                error_text=error_text,
            )

        try:
            response = requests.get(target_url, timeout=6)
            status_code = response.status_code
            response_snippet = response.text[:1200]
            snippet_for_log = f"status={status_code}\n{response_snippet}"
        except Exception as exc:
            error_text = str(exc)
            snippet_for_log = f"error={error_text}"

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO integration_logs (user_id, target_url, snippet)
                    VALUES (%s, %s, %s)
                    RETURNING id
                    """,
                    (user["id"], target_url, snippet_for_log),
                )
                integration_log_id = cur.fetchone()[0]
                log_admin_action(
                    cur,
                    actor_id=user["id"],
                    action="integration.fetch",
                    target_type="integration_log",
                    target_id=integration_log_id,
                    details=f"url={target_url}\n{snippet_for_log[:1200]}",
                )
            conn.commit()

    return render_template(
        "integrations/fetch.html",
        target_url=target_url,
        status_code=status_code,
        response_snippet=response_snippet,
        error_text=error_text,
    )


@integrations_bp.get("/logs")
@role_required("admin")
def integration_logs():
    """Render list of saved integration fetch logs for current user."""
    user = current_user()
    if not user:
        raise RuntimeError("Missing authenticated user context.")
    page = _parse_page(request.args.get("page"))
    url_filter = request.args.get("url", "").strip()
    offset = (page - 1) * PAGE_SIZE

    where_parts = ["user_id = %s"]
    params: list[object] = [user["id"]]
    if url_filter:
        where_parts.append("target_url ILIKE %s")
        params.append(f"%{url_filter}%")
    where_sql = " AND ".join(where_parts)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT COUNT(*)
                FROM integration_logs
                WHERE """
                + where_sql,
                tuple(params),
            )
            total_count = cur.fetchone()[0]

            cur.execute(
                """
                SELECT id, target_url, snippet, created_at
                FROM integration_logs
                WHERE """
                + where_sql
                + """
                ORDER BY id DESC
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
            "target_url": row[1],
            "snippet": row[2],
            "created_at": row[3],
        }
        for row in rows
    ]
    return render_template(
        "integrations/logs.html",
        logs=logs,
        page=page,
        has_prev=has_prev,
        has_next=has_next,
        url_filter=url_filter,
    )
