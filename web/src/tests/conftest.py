from __future__ import annotations

import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import app as app_module
import auth_state
from tests.helpers import ScriptedConnection, make_get_connection


@pytest.fixture
def flask_app(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://tester:secret@db:5432/tp_lab")
    monkeypatch.setattr(app_module, "current_user", lambda: None)
    application = app_module.create_app()
    application.config.update(TESTING=True)
    return application


@pytest.fixture
def client(flask_app):
    return flask_app.test_client()


@pytest.fixture
def login_session():
    def _login(client, user_id: int = 1):
        with client.session_transaction() as session:
            session["user_id"] = user_id

    return _login


@pytest.fixture
def set_connection(monkeypatch):
    def _set(module, script: list[dict]):
        conn = ScriptedConnection(script)
        monkeypatch.setattr(module, "get_connection", make_get_connection(conn))
        return conn

    return _set


@pytest.fixture
def set_current_user(monkeypatch):
    def _set(module, user):
        monkeypatch.setattr(module, "current_user", lambda: user, raising=False)
        monkeypatch.setattr(auth_state, "current_user", lambda: user)

    return _set
