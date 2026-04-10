from __future__ import annotations

"""Ticket and comment routes for the helpdesk module."""

from flask import flash, redirect, render_template, request, url_for

from auth_state import current_user, login_required
from db import get_connection
from routes import tickets_bp


@tickets_bp.get("/")
@login_required
def list_tickets():
    """List tickets owned by current user."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, title, status, created_at
                FROM tickets
                WHERE owner_id = %s
                ORDER BY id DESC
                """,
                (user["id"],),
            )
            rows = cur.fetchall()

    tickets = [
        {"id": row[0], "title": row[1], "status": row[2], "created_at": row[3]}
        for row in rows
    ]
    return render_template("tickets/list.html", tickets=tickets)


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
        if not title or not body:
            flash("Podaj tytuł i treść zgłoszenia.")
            return render_template("tickets/new.html", title=title, body=body)

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO tickets (owner_id, title, body, status)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id
                    """,
                    (user["id"], title, body, "open"),
                )
                ticket_id = cur.fetchone()[0]
            conn.commit()

        return redirect(url_for("tickets.ticket_details", ticket_id=ticket_id))

    return render_template("tickets/new.html", title="", body="")


@tickets_bp.get("/<int:ticket_id>")
@login_required
def ticket_details(ticket_id: int):
    """Show ticket details and related comments."""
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
    return render_template("tickets/details.html", ticket=ticket, comments=comments)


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
