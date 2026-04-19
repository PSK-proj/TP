from __future__ import annotations

import routes.auth as auth_routes
import routes.public as public_routes


def test_home_renders_counts(client, set_connection):
    set_connection(
        public_routes,
        [
            {"contains": "COUNT(*) FROM users", "fetchone": (4,)},
            {"contains": "COUNT(*) FROM tickets", "fetchone": (9,)},
        ],
    )
    response = client.get("/")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert ">4<" in text
    assert ">9<" in text


def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_register_get(client):
    response = client.get("/auth/register")
    assert response.status_code == 200
    assert "Rejestracja" in response.get_data(as_text=True)


def test_register_rejects_short_password(client):
    response = client.post(
        "/auth/register",
        data={"email": "u@tp.local", "password": "123"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "Podaj email i hasło min. 4 znaki." in response.get_data(as_text=True)


def test_register_success_sets_session_and_redirects(client, set_connection):
    conn = set_connection(
        auth_routes,
        [{"contains": "INSERT INTO users", "fetchone": (21,)}],
    )
    response = client.post(
        "/auth/register",
        data={"email": "u@tp.local", "password": "1234"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/profile")
    with client.session_transaction() as sess:
        assert sess["user_id"] == 21
    assert conn.commit_count == 1


def test_register_duplicate_email(client, set_connection, monkeypatch):
    class DummyUniqueViolation(Exception):
        pass

    class DummyErrors:
        UniqueViolation = DummyUniqueViolation

    class DummyPsycopg:
        errors = DummyErrors

    monkeypatch.setattr(auth_routes, "psycopg", DummyPsycopg)
    set_connection(
        auth_routes,
        [{"contains": "INSERT INTO users", "raise": DummyUniqueViolation()}],
    )
    response = client.post(
        "/auth/register",
        data={"email": "u@tp.local", "password": "1234"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "Konto z tym adresem już istnieje." in response.get_data(as_text=True)


def test_login_get(client):
    response = client.get("/auth/login")
    assert response.status_code == 200
    assert "Logowanie" in response.get_data(as_text=True)


def test_login_success(client, set_connection):
    set_connection(
        auth_routes,
        [{"contains": "SELECT id, password_hash", "fetchone": (3, "goodpass")}],
    )
    response = client.post(
        "/auth/login",
        data={"email": "user@tp.local", "password": "goodpass"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/profile")


def test_login_failure(client, set_connection):
    set_connection(
        auth_routes,
        [{"contains": "SELECT id, password_hash", "fetchone": (3, "goodpass")}],
    )
    response = client.post(
        "/auth/login",
        data={"email": "user@tp.local", "password": "badpass"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "Błędny email lub hasło." in response.get_data(as_text=True)


def test_logout_clears_session(client, login_session):
    login_session(client, user_id=5)
    response = client.get("/auth/logout", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_reset_without_email(client):
    response = client.post("/auth/reset", data={"email": ""}, follow_redirects=True)
    assert response.status_code == 200
    assert "Podaj email." in response.get_data(as_text=True)


def test_reset_sets_predictable_token(client, set_connection):
    conn = set_connection(auth_routes, [{"contains": "UPDATE users SET reset_token"}])
    response = client.post(
        "/auth/reset",
        data={"email": "admin@tplab.local"},
        follow_redirects=True,
    )
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Token resetu: reset-admin" in text
    assert conn.commit_count == 1


def test_reset_confirm_rejects_invalid_input(client):
    response = client.post(
        "/auth/reset/confirm",
        data={"email": "a@b.c", "token": "x", "new_password": "1"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "Podaj poprawne dane." in response.get_data(as_text=True)


def test_reset_confirm_rejects_wrong_token(client, set_connection):
    set_connection(
        auth_routes,
        [{"contains": "SELECT id, reset_token", "fetchone": (7, "expected-token")}],
    )
    response = client.post(
        "/auth/reset/confirm",
        data={"email": "admin@tplab.local", "token": "wrong", "new_password": "new1234"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "Nieprawidłowy token." in response.get_data(as_text=True)


def test_reset_confirm_success(client, set_connection):
    conn = set_connection(
        auth_routes,
        [
            {"contains": "SELECT id, reset_token", "fetchone": (7, "good-token")},
            {"contains": "UPDATE users SET password_hash"},
        ],
    )
    response = client.post(
        "/auth/reset/confirm",
        data={"email": "admin@tplab.local", "token": "good-token", "new_password": "new1234"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/login")
    assert conn.commit_count == 1


def test_profile_redirects_when_current_user_missing(client, login_session, set_current_user):
    login_session(client, user_id=7)
    set_current_user(auth_routes, None)
    response = client.get("/auth/profile", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/login")


def test_profile_renders_when_current_user_exists(client, login_session, set_current_user):
    login_session(client, user_id=7)
    set_current_user(auth_routes, {"id": 7, "email": "u@tp.local", "role": "user"})
    response = client.get("/auth/profile")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "u@tp.local" in text
