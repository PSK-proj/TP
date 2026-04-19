from __future__ import annotations

"""Ticket and comment routes for the helpdesk module."""

from flask import flash, redirect, render_template, request, url_for

from audit_log import log_admin_action
from auth_state import current_user, login_required, role_required
from db import get_connection
from routes import tickets_bp
from routes.imports import parse_ticket_xml_payload

PAGE_SIZE = 10
ALLOWED_STATUSES = {"open", "in_progress", "resolved"}
STATUS_TRANSITIONS = {
    "open": {"in_progress"},
    "in_progress": {"resolved"},
    "resolved": set(),
}


def _parse_page(raw_value: str | None) -> int:
    try:
        value = int(raw_value or "1")
    except ValueError:
        return 1
    return 1 if value < 1 else value


def _normalize_status(raw_status: str) -> str:
    value = raw_status.strip().lower()
    if value in ALLOWED_STATUSES:
        return value
    return "open"


@tickets_bp.get("/")
@login_required
def list_tickets():
    """List tickets with pagination and optional status filter."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))

    page = _parse_page(request.args.get("page"))
    status_filter = request.args.get("status", "").strip().lower()
    if status_filter not in ALLOWED_STATUSES:
        status_filter = ""
    offset = (page - 1) * PAGE_SIZE

    where_parts = []
    params: list[object] = []
    if user["role"] == "user":
        where_parts.append("t.owner_id = %s")
        params.append(user["id"])
    if status_filter:
        where_parts.append("t.status = %s")
        params.append(status_filter)

    where_sql = ""
    if where_parts:
        where_sql = "WHERE " + " AND ".join(where_parts)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT COUNT(*)
                FROM tickets t
                """
                + where_sql,
                tuple(params),
            )
            total_count = cur.fetchone()[0]

            cur.execute(
                """
                SELECT t.id, u.email, t.title, t.status, t.created_at
                FROM tickets t
                JOIN users u ON u.id = t.owner_id
                """
                + where_sql
                + """
                ORDER BY t.id DESC
                LIMIT %s OFFSET %s
                """,
                tuple([*params, PAGE_SIZE, offset]),
            )
            rows = cur.fetchall()

    has_prev = page > 1
    has_next = page * PAGE_SIZE < total_count
    tickets = [
        {
            "id": row[0],
            "owner_email": row[1],
            "title": row[2],
            "status": row[3],
            "created_at": row[4],
        }
        for row in rows
    ]
    return render_template(
        "tickets/list.html",
        tickets=tickets,
        user=user,
        page=page,
        has_prev=has_prev,
        has_next=has_next,
        status_filter=status_filter,
    )


@tickets_bp.get("/search")
@login_required
def search_tickets():
    """Search tickets by free-text query."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))

    q = request.args.get("q", "").strip()
    tickets = []
    if q:
        raw_sql = (
            "SELECT t.id, u.email, t.title, t.status, t.created_at "
            "FROM tickets t JOIN users u ON u.id = t.owner_id "
            f"WHERE t.owner_id = {user['id']} AND (t.title ILIKE '%{q}%' OR t.body ILIKE '%{q}%') "
            "ORDER BY t.id DESC"
        )
        try:
            with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(raw_sql)
                    rows = cur.fetchall()
            tickets = [
                {
                    "id": row[0],
                    "owner_email": row[1],
                    "title": row[2],
                    "status": row[3],
                    "created_at": row[4],
                }
                for row in rows
            ]
        except Exception:
            flash("Błąd wykonania zapytania wyszukiwania.")

    return render_template("tickets/search.html", q=q, tickets=tickets)


@tickets_bp.route("/new", methods=["GET", "POST"])
@login_required
def create_ticket():
    """Create a new ticket for current user."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        xml_payload = request.form.get("xml_payload", "")
        status = "open"
        xml_import_result = ""
        if xml_payload.strip():
            parsed_xml, parse_error = parse_ticket_xml_payload(xml_payload)
            if parse_error:
                flash(f"Błąd parsowania XML: {parse_error}")
                return render_template("tickets/new.html", title=title, body=body, xml_payload=xml_payload)
            if parsed_xml:
                xml_title = parsed_xml.get("title", "")
                xml_body = parsed_xml.get("body", "")
                xml_reporter = parsed_xml.get("reporter", "")
                status = _normalize_status(parsed_xml.get("status", "open"))
                if xml_title:
                    title = xml_title if not title else f"{title} | {xml_title}"
                if xml_body:
                    body = xml_body if not body else f"{body}\n\n[Dane XML]\n{xml_body}"
                xml_import_result = "\n".join(
                    [
                        f"root={parsed_xml.get('root_tag', '')}",
                        f"reporter={xml_reporter}",
                        f"title={xml_title}",
                        f"body={xml_body}",
                        f"status={status}",
                    ]
                )

        if not title or not body:
            flash("Podaj tytuł i treść zgłoszenia.")
            return render_template("tickets/new.html", title=title, body=body, xml_payload=xml_payload)

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO tickets (owner_id, title, body, status)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id
                    """,
                    (user["id"], title[:255], body, _normalize_status(status)),
                )
                ticket_id = cur.fetchone()[0]
                cur.execute(
                    """
                    INSERT INTO ticket_status_history (ticket_id, changed_by_user_id, old_status, new_status, note)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (ticket_id, user["id"], None, _normalize_status(status), "ticket-created"),
                )
                if xml_import_result:
                    cur.execute(
                        """
                        INSERT INTO import_jobs (user_id, source, result)
                        VALUES (%s, %s, %s)
                        """,
                        (user["id"], "ticket_xml", f"{xml_import_result}\ncreated_ticket_id={ticket_id}"),
                    )
            conn.commit()

        return redirect(url_for("tickets.ticket_details", ticket_id=ticket_id))

    return render_template("tickets/new.html", title="", body="", xml_payload="")


@tickets_bp.get("/<int:ticket_id>")
@login_required
def ticket_details(ticket_id: int):
    """Show ticket details and related comments."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT t.id, t.owner_id, u.email, t.title, t.body, t.status, t.created_at
                FROM tickets t
                JOIN users u ON u.id = t.owner_id
                WHERE t.id = %s
                """,
                (ticket_id,),
            )
            ticket_row = cur.fetchone()
            if not ticket_row:
                flash("Nie znaleziono zgłoszenia.")
                return redirect(url_for("tickets.list_tickets"))

            cur.execute(
                """
                SELECT c.id, c.body, c.created_at, u.email
                FROM comments c
                JOIN users u ON u.id = c.author_id
                WHERE c.ticket_id = %s
                ORDER BY c.id ASC
                """,
                (ticket_id,),
            )
            comment_rows = cur.fetchall()
            cur.execute(
                """
                SELECT h.id, h.old_status, h.new_status, h.note, h.created_at, u.email
                FROM ticket_status_history h
                JOIN users u ON u.id = h.changed_by_user_id
                WHERE h.ticket_id = %s
                ORDER BY h.id DESC
                LIMIT 25
                """,
                (ticket_id,),
            )
            history_rows = cur.fetchall()

    ticket = {
        "id": ticket_row[0],
        "owner_id": ticket_row[1],
        "owner_email": ticket_row[2],
        "title": ticket_row[3],
        "body": ticket_row[4],
        "status": ticket_row[5],
        "created_at": ticket_row[6],
    }
    comments = [
        {
            "id": row[0],
            "body": row[1],
            "created_at": row[2],
            "author_email": row[3],
        }
        for row in comment_rows
    ]
    status_history = [
        {
            "id": row[0],
            "old_status": row[1],
            "new_status": row[2],
            "note": row[3],
            "created_at": row[4],
            "changed_by": row[5],
        }
        for row in history_rows
    ]
    can_change_status = user is not None and user.get("role") in {"support", "admin"}
    return render_template(
        "tickets/details.html",
        ticket=ticket,
        comments=comments,
        status_history=status_history,
        can_change_status=can_change_status,
        allowed_statuses=sorted(ALLOWED_STATUSES),
    )


@tickets_bp.post("/<int:ticket_id>/comments")
@login_required
def add_comment(ticket_id: int):
    """Add a new comment to selected ticket."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))

    body = request.form.get("body", "").strip()
    if not body:
        flash("Komentarz nie może być pusty.")
        return redirect(url_for("tickets.ticket_details", ticket_id=ticket_id))

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM tickets WHERE id = %s", (ticket_id,))
            ticket_exists = cur.fetchone()
            if not ticket_exists:
                flash("Nie znaleziono zgłoszenia.")
                return redirect(url_for("tickets.list_tickets"))

            cur.execute(
                """
                INSERT INTO comments (ticket_id, author_id, body)
                VALUES (%s, %s, %s)
                """,
                (ticket_id, user["id"], body),
            )
        conn.commit()

    return redirect(url_for("tickets.ticket_details", ticket_id=ticket_id))


@tickets_bp.post("/<int:ticket_id>/status")
@role_required("support", "admin")
def update_ticket_status(ticket_id: int):
    """Update ticket status and append change to status history."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))

    requested_status = request.form.get("new_status", "").strip().lower()
    if requested_status not in ALLOWED_STATUSES:
        flash("Podano nieprawidłowy status.")
        return redirect(url_for("tickets.ticket_details", ticket_id=ticket_id))
    new_status = requested_status
    note = request.form.get("note", "").strip()

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT status FROM tickets WHERE id = %s", (ticket_id,))
            row = cur.fetchone()
            if not row:
                flash("Nie znaleziono zgłoszenia.")
                return redirect(url_for("tickets.list_tickets"))
            current_status = row[0]
            if current_status == new_status:
                flash("Status zgłoszenia nie został zmieniony.")
                return redirect(url_for("tickets.ticket_details", ticket_id=ticket_id))

            transition_allowed = new_status in STATUS_TRANSITIONS.get(current_status, set())
            if user["role"] != "admin" and not transition_allowed:
                flash("Niedozwolona zmiana statusu dla tej roli.")
                return redirect(url_for("tickets.ticket_details", ticket_id=ticket_id))

            cur.execute(
                "UPDATE tickets SET status = %s WHERE id = %s",
                (new_status, ticket_id),
            )
            cur.execute(
                """
                INSERT INTO ticket_status_history (ticket_id, changed_by_user_id, old_status, new_status, note)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (ticket_id, user["id"], current_status, new_status, note[:500]),
            )
            history_id = cur.fetchone()[0]
            if user["role"] in {"admin", "support"}:
                log_admin_action(
                    cur,
                    actor_id=user["id"],
                    action="ticket.status_change",
                    target_type="ticket",
                    target_id=ticket_id,
                    details=f"history_id={history_id}\nfrom={current_status}\nto={new_status}\nnote={note[:500]}",
                )
        conn.commit()

    flash("Status zgłoszenia został zaktualizowany.")
    return redirect(url_for("tickets.ticket_details", ticket_id=ticket_id))
