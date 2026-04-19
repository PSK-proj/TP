from __future__ import annotations

"""XML import routes and import history views."""

from flask import redirect, render_template, request, url_for
from lxml import etree

from auth_state import current_user, login_required
from db import get_connection
from routes import imports_bp

PAGE_SIZE = 15


def parse_ticket_xml_payload(xml_payload: str) -> tuple[dict[str, str] | None, str]:
    """Parse XML payload used in ticket form and extract selected fields."""
    try:
        parser = etree.XMLParser(resolve_entities=True, load_dtd=True, no_network=False)
        root = etree.fromstring(xml_payload.encode("utf-8"), parser=parser)
        parsed = {
            "root_tag": root.tag,
            "title": (root.findtext("title") or "").strip(),
            "body": (root.findtext("body") or "").strip(),
            "reporter": (root.findtext("reporter") or "").strip(),
            "status": (root.findtext("status") or "open").strip() or "open",
        }
        return parsed, ""
    except Exception as exc:
        return None, str(exc)


def _parse_page(raw_value: str | None) -> int:
    try:
        value = int(raw_value or "1")
    except ValueError:
        return 1
    return 1 if value < 1 else value


@imports_bp.get("/logs")
@login_required
def import_logs():
    """Render import history for current user."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))
    page = _parse_page(request.args.get("page"))
    source_filter = request.args.get("source", "").strip()
    offset = (page - 1) * PAGE_SIZE

    where_parts = ["user_id = %s"]
    params: list[object] = [user["id"]]
    if source_filter:
        where_parts.append("source ILIKE %s")
        params.append(f"%{source_filter}%")
    where_sql = " AND ".join(where_parts)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT COUNT(*)
                FROM import_jobs
                WHERE """
                + where_sql,
                tuple(params),
            )
            total_count = cur.fetchone()[0]

            cur.execute(
                """
                SELECT id, source, result, created_at
                FROM import_jobs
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
            "source": row[1],
            "result": row[2],
            "created_at": row[3],
        }
        for row in rows
    ]
    return render_template(
        "imports/logs.html",
        logs=logs,
        page=page,
        has_prev=has_prev,
        has_next=has_next,
        source_filter=source_filter,
    )
