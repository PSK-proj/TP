from __future__ import annotations

"""XML import routes and import history views."""

from flask import flash, redirect, render_template, request, url_for
from lxml import etree

from auth_state import current_user, login_required
from db import get_connection
from routes import imports_bp


@imports_bp.route("/xml", methods=["GET", "POST"])
@login_required
def import_xml():
    """Parse user XML payload and persist import result."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))

    xml_payload = ""
    result = ""
    parse_error = ""
    parsed = None
    if request.method == "POST":
        xml_payload = request.form.get("xml_payload", "")
        if not xml_payload.strip():
            flash("Wklej treść XML.")
            return render_template(
                "imports/xml.html",
                xml_payload=xml_payload,
                result=result,
                parse_error=parse_error,
                parsed=parsed,
            )

        try:
            parser = etree.XMLParser(resolve_entities=True, load_dtd=True, no_network=False)
            root = etree.fromstring(xml_payload.encode("utf-8"), parser=parser)
            title = (root.findtext("title") or "").strip()
            body = (root.findtext("body") or "").strip()
            reporter = (root.findtext("reporter") or "").strip()
            parsed = {
                "root_tag": root.tag,
                "title": title,
                "body": body,
                "reporter": reporter,
            }
            result = "\n".join(
                [
                    f"root={root.tag}",
                    f"reporter={reporter}",
                    f"title={title}",
                    f"body={body}",
                ]
            )
        except Exception as exc:
            parse_error = str(exc)
            result = f"error={parse_error}"

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO import_jobs (user_id, source, result)
                    VALUES (%s, %s, %s)
                    """,
                    (user["id"], "xml", result),
                )
            conn.commit()

    return render_template(
        "imports/xml.html",
        xml_payload=xml_payload,
        result=result,
        parse_error=parse_error,
        parsed=parsed,
    )


@imports_bp.get("/logs")
@login_required
def import_logs():
    """Render import history for current user."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, source, result, created_at
                FROM import_jobs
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
            "source": row[1],
            "result": row[2],
            "created_at": row[3],
        }
        for row in rows
    ]
    return render_template("imports/logs.html", logs=logs)
