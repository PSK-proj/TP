from __future__ import annotations

"""Backup restore routes and restore history views."""

import base64
import pickle

from flask import flash, redirect, render_template, request, url_for

from auth_state import current_user, login_required
from db import get_connection
from routes import backups_bp


@backups_bp.route("/restore", methods=["GET", "POST"])
@login_required
def restore_backup():
    """Restore backup object from Base64-encoded serialized payload."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))

    backup_name = ""
    payload_b64 = ""
    restore_result = ""
    restore_error = ""
    restored_type = ""
    if request.method == "POST":
        backup_name = request.form.get("backup_name", "").strip()
        payload_b64 = request.form.get("payload_b64", "").strip()
        if not backup_name or not payload_b64:
            flash("Podaj nazwę backupu i payload Base64.")
            return render_template(
                "backups/restore.html",
                backup_name=backup_name,
                payload_b64=payload_b64,
                restore_result=restore_result,
                restore_error=restore_error,
                restored_type=restored_type,
            )

        log_result = ""
        try:
            raw_data = base64.b64decode(payload_b64)
            restored = pickle.loads(raw_data)
            restored_type = type(restored).__name__
            restore_result = repr(restored)
            log_result = f"type={restored_type}\nvalue={restore_result[:1800]}"
        except Exception as exc:
            restore_error = str(exc)
            log_result = f"error={restore_error}"

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO backup_jobs (user_id, filename, result)
                    VALUES (%s, %s, %s)
                    """,
                    (user["id"], backup_name[:255], log_result),
                )
            conn.commit()

    return render_template(
        "backups/restore.html",
        backup_name=backup_name,
        payload_b64=payload_b64,
        restore_result=restore_result,
        restore_error=restore_error,
        restored_type=restored_type,
    )


@backups_bp.get("/logs")
@login_required
def backup_logs():
    """Render restore operation logs for current user."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, filename, result, created_at
                FROM backup_jobs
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
            "filename": row[1],
            "result": row[2],
            "created_at": row[3],
        }
        for row in rows
    ]
    return render_template("backups/logs.html", logs=logs)
