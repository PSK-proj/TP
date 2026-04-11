from __future__ import annotations

from flask import Flask, session

import auth_state
import db
from tests.helpers import ScriptedConnection, make_get_connection


def test_set_and_clear_login():
    app = Flask(__name__)
    app.secret_key = "test"
    with app.test_request_context("/"):
        auth_state.set_login(10)
        assert session["user_id"] == 10
        auth_state.clear_login()
        assert "user_id" not in session


def test_current_user_returns_none_without_session():
    app = Flask(__name__)
    app.secret_key = "test"
    with app.test_request_context("/"):
        assert auth_state.current_user() is None


def test_current_user_returns_none_when_user_missing(monkeypatch):
    app = Flask(__name__)
    app.secret_key = "test"
    conn = ScriptedConnection([{"contains": "FROM users", "fetchone": None}])
    monkeypatch.setattr(auth_state, "get_connection", make_get_connection(conn))
    with app.test_request_context("/"):
        session["user_id"] = 4
        assert auth_state.current_user() is None


def test_current_user_returns_user_dict(monkeypatch):
    app = Flask(__name__)
    app.secret_key = "test"
    conn = ScriptedConnection([{"contains": "FROM users", "fetchone": (7, "u@test", "admin")}])
    monkeypatch.setattr(auth_state, "get_connection", make_get_connection(conn))
    with app.test_request_context("/"):
        session["user_id"] = 7
        user = auth_state.current_user()
    assert user == {"id": 7, "email": "u@test", "role": "admin"}


def test_login_required_redirects_without_session():
    app = Flask(__name__)
    app.secret_key = "test"
    app.add_url_rule("/auth/login", "auth.login", lambda: "login")

    @auth_state.login_required
    def protected():
        return "ok"

    with app.test_request_context("/secure"):
        response = protected()
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/auth/login")


def test_login_required_calls_view_with_session():
    app = Flask(__name__)
    app.secret_key = "test"
    app.add_url_rule("/auth/login", "auth.login", lambda: "login")

    @auth_state.login_required
    def protected():
        return "ok"

    with app.test_request_context("/secure"):
        session["user_id"] = 1
        assert protected() == "ok"


def test_role_required_redirects_without_session():
    app = Flask(__name__)
    app.secret_key = "test"
    app.add_url_rule("/auth/login", "auth.login", lambda: "login")

    @auth_state.role_required("admin")
    def protected():
        return "ok"

    with app.test_request_context("/secure"):
        response = protected()
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/auth/login")


def test_role_required_redirects_for_wrong_role(monkeypatch):
    app = Flask(__name__)
    app.secret_key = "test"
    app.add_url_rule("/auth/login", "auth.login", lambda: "login")
    app.add_url_rule("/auth/profile", "auth.profile", lambda: "profile")
    monkeypatch.setattr(auth_state, "current_user", lambda: {"id": 1, "email": "u@tp", "role": "user"})

    @auth_state.role_required("admin")
    def protected():
        return "ok"

    with app.test_request_context("/secure"):
        session["user_id"] = 1
        response = protected()
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/auth/profile")


def test_role_required_allows_matching_role(monkeypatch):
    app = Flask(__name__)
    app.secret_key = "test"
    app.add_url_rule("/auth/login", "auth.login", lambda: "login")
    monkeypatch.setattr(auth_state, "current_user", lambda: {"id": 1, "email": "a@tp", "role": "admin"})

    @auth_state.role_required("admin")
    def protected():
        return "ok"

    with app.test_request_context("/secure"):
        session["user_id"] = 1
        assert protected() == "ok"


def test_db_get_connection_closes_connection(monkeypatch):
    class DummyConnection:
        def __init__(self):
            self.closed = False

        def close(self):
            self.closed = True

    class DummySettings:
        database_url = "postgresql://x:y@db:5432/z"

    dummy_conn = DummyConnection()
    captured = {}

    def fake_connect(url):
        captured["url"] = url
        return dummy_conn

    monkeypatch.setattr(db, "load_settings", lambda: DummySettings())
    monkeypatch.setattr(db.psycopg, "connect", fake_connect)

    with db.get_connection() as conn:
        assert conn is dummy_conn
        assert captured["url"] == "postgresql://x:y@db:5432/z"

    assert dummy_conn.closed is True


def test_db_get_connection_closes_on_exception(monkeypatch):
    class DummyConnection:
        def __init__(self):
            self.closed = False

        def close(self):
            self.closed = True

    class DummySettings:
        database_url = "postgresql://x:y@db:5432/z"

    dummy_conn = DummyConnection()
    monkeypatch.setattr(db, "load_settings", lambda: DummySettings())
    monkeypatch.setattr(db.psycopg, "connect", lambda _: dummy_conn)

    try:
        with db.get_connection():
            raise ValueError("boom")
    except ValueError:
        pass

    assert dummy_conn.closed is True
