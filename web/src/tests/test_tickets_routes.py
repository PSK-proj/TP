from __future__ import annotations

import routes.tickets as tickets_routes


def test_tickets_route_requires_login(client):
    response = client.get("/tickets/", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/login")


def test_list_tickets_redirects_when_current_user_none(client, login_session, set_current_user):
    login_session(client, user_id=2)
    set_current_user(tickets_routes, None)
    response = client.get("/tickets/", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/login")


def test_list_tickets_success(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, {"id": 3, "email": "u@tp", "role": "user"})
    set_connection(
        tickets_routes,
        [
            {"contains": "COUNT(*)", "fetchone": (1,)},
            {"contains": "FROM tickets t", "fetchall": [(5, "owner@tp.local", "Ticket A", "open", "2026-04-09")]},
        ],
    )
    response = client.get("/tickets/")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Ticket A" in text


def test_search_tickets_with_empty_query(client, login_session, set_current_user):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, {"id": 3, "email": "u@tp", "role": "user"})
    response = client.get("/tickets/search")
    assert response.status_code == 200
    assert "Brak wyników." in response.get_data(as_text=True)


def test_search_tickets_success(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, {"id": 3, "email": "u@tp", "role": "user"})
    set_connection(
        tickets_routes,
        [
            {
                "contains": "ILIKE",
                "fetchall": [(9, "owner@tp.local", "Match Title", "open", "2026-04-09")],
            }
        ],
    )
    response = client.get("/tickets/search?q=match")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Match Title" in text
    assert "owner@tp.local" in text


def test_search_tickets_query_error_shows_flash(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, {"id": 3, "email": "u@tp", "role": "user"})
    set_connection(
        tickets_routes,
        [{"contains": "ILIKE", "raise": RuntimeError("sql error")}],
    )
    response = client.get("/tickets/search?q=boom")
    assert response.status_code == 200
    assert "Błąd wykonania zapytania wyszukiwania." in response.get_data(as_text=True)


def test_create_ticket_get(client, login_session, set_current_user):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, {"id": 3, "email": "u@tp", "role": "user"})
    response = client.get("/tickets/new")
    assert response.status_code == 200
    assert "Nowe zgłoszenie" in response.get_data(as_text=True)
    assert "Log XML (opcjonalnie)" in response.get_data(as_text=True)


def test_create_ticket_rejects_empty_fields(client, login_session, set_current_user):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, {"id": 3, "email": "u@tp", "role": "user"})
    response = client.post("/tickets/new", data={"title": "", "body": ""})
    assert response.status_code == 200
    assert "Podaj tytuł i treść zgłoszenia." in response.get_data(as_text=True)


def test_create_ticket_success(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, {"id": 3, "email": "u@tp", "role": "user"})
    conn = set_connection(
        tickets_routes,
        [{"contains": "INSERT INTO tickets", "fetchone": (88,)}],
    )
    response = client.post(
        "/tickets/new",
        data={"title": "Nowy", "body": "Treść"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/tickets/88")
    assert conn.commit_count == 1


def test_create_ticket_success_from_xml_payload(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, {"id": 3, "email": "u@tp", "role": "user"})
    conn = set_connection(
        tickets_routes,
        [
            {"contains": "INSERT INTO tickets", "fetchone": (91,)},
            {"contains": "INSERT INTO ticket_status_history"},
            {"contains": "INSERT INTO import_jobs"},
        ],
    )
    payload = "<ticket><reporter>sensor</reporter><title>XML Title</title><body>XML Body</body><status>open</status></ticket>"
    response = client.post(
        "/tickets/new",
        data={"title": "", "body": "", "xml_payload": payload},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/tickets/91")
    assert conn.commit_count == 1


def test_create_ticket_rejects_invalid_xml_payload(client, login_session, set_current_user):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, {"id": 3, "email": "u@tp", "role": "user"})
    response = client.post(
        "/tickets/new",
        data={"title": "A", "body": "B", "xml_payload": "<ticket>"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "Błąd parsowania XML:" in response.get_data(as_text=True)


def test_ticket_details_not_found(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, {"id": 3, "email": "u@tp", "role": "user"})
    set_connection(
        tickets_routes,
        [{"contains": "FROM tickets t", "fetchone": None}],
    )
    response = client.get("/tickets/999", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/tickets/")


def test_ticket_details_success(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, {"id": 3, "email": "support@tp.local", "role": "support"})
    set_connection(
        tickets_routes,
        [
            {
                "contains": "FROM tickets t",
                "fetchone": (5, 3, "owner@tp.local", "Title X", "Body X", "open", "2026-04-09"),
            },
            {
                "contains": "FROM comments c",
                "fetchall": [(1, "<b>hello</b>", "2026-04-09", "a@tp.local")],
            },
            {
                "contains": "FROM ticket_status_history h",
                "fetchall": [(1, "open", "in_progress", "note", "2026-04-09", "support@tp.local")],
            },
        ],
    )
    response = client.get("/tickets/5")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Title X" in text
    assert "<b>hello</b>" in text
    assert "Historia statusu" in text


def test_add_comment_redirects_when_current_user_missing(client, login_session, set_current_user):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, None)
    response = client.post("/tickets/1/comments", data={"body": "abc"}, follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/login")


def test_add_comment_rejects_empty_body(client, login_session, set_current_user):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, {"id": 3, "email": "u@tp", "role": "user"})
    response = client.post("/tickets/1/comments", data={"body": "   "}, follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/tickets/1")


def test_add_comment_redirects_when_ticket_missing(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, {"id": 3, "email": "u@tp", "role": "user"})
    set_connection(
        tickets_routes,
        [{"contains": "SELECT id FROM tickets", "fetchone": None}],
    )
    response = client.post("/tickets/77/comments", data={"body": "abc"}, follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/tickets/")


def test_add_comment_success(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=3)
    set_current_user(tickets_routes, {"id": 3, "email": "u@tp", "role": "user"})
    conn = set_connection(
        tickets_routes,
        [
            {"contains": "SELECT id FROM tickets", "fetchone": (1,)},
            {"contains": "INSERT INTO comments"},
        ],
    )
    response = client.post("/tickets/1/comments", data={"body": "abc"}, follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/tickets/1")
    assert conn.commit_count == 1


def test_update_ticket_status_support_success(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=2)
    set_current_user(tickets_routes, {"id": 2, "email": "support@tp.local", "role": "support"})
    conn = set_connection(
        tickets_routes,
        [
            {"contains": "SELECT status FROM tickets", "fetchone": ("open",)},
            {"contains": "UPDATE tickets SET status"},
            {"contains": "INSERT INTO ticket_status_history", "fetchone": (71,)},
            {"contains": "INSERT INTO audit_logs"},
        ],
    )
    response = client.post(
        "/tickets/10/status",
        data={"new_status": "in_progress", "note": "w toku"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/tickets/10")
    assert conn.commit_count == 1


def test_update_ticket_status_support_rejects_invalid_transition(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=2)
    set_current_user(tickets_routes, {"id": 2, "email": "support@tp.local", "role": "support"})
    set_connection(
        tickets_routes,
        [
            {"contains": "SELECT status FROM tickets", "fetchone": ("open",)},
        ],
    )
    response = client.post(
        "/tickets/10/status",
        data={"new_status": "resolved"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/tickets/10")
