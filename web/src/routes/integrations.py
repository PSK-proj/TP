from __future__ import annotations

"""Integration routes for fetching external URLs and showing logs."""

import requests
from flask import flash, redirect, render_template, request, url_for

from auth_state import current_user, login_required
from db import get_connection
from routes import integrations_bp


@integrations_bp.route("/fetch", methods=["GET", "POST"])
@login_required
def fetch_url():
    """Fetch target URL and store response snippet in integration logs."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))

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
                    """,
                    (user["id"], target_url, snippet_for_log),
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
@login_required
def integration_logs():
    """Render list of saved integration fetch logs for current user."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, target_url, snippet, created_at
                FROM integration_logs
                WHERE user_id = %s
                ORDER BY id DESC
                LIMIT 50
                """,
                (user["id"],),
            )
            rows = cur.fetchall()

    logs = [
        {
            "id": row[0],
            "target_url": row[1],
            "snippet": row[2],
            "created_at": row[3],
        }
        for row in rows
    ]
    return render_template("integrations/logs.html", logs=logs)
