from __future__ import annotations

import base64
import pickle

import routes.backups as backups_routes
import routes.imports as imports_routes
import routes.integrations as integrations_routes


def test_integrations_fetch_get(client, login_session, set_current_user):
    login_session(client, user_id=4)
    set_current_user(integrations_routes, {"id": 4, "email": "u@tp", "role": "user"})
    response = client.get("/integrations/fetch")
    assert response.status_code == 200
    assert "Pobierz URL" in response.get_data(as_text=True)


def test_integrations_fetch_rejects_empty_url(client, login_session, set_current_user):
    login_session(client, user_id=4)
    set_current_user(integrations_routes, {"id": 4, "email": "u@tp", "role": "user"})
    response = client.post("/integrations/fetch", data={"target_url": ""})
    assert response.status_code == 200
    assert "Podaj URL." in response.get_data(as_text=True)


def test_integrations_fetch_success(client, login_session, set_current_user, set_connection, monkeypatch):
    class DummyResponse:
        status_code = 200
        text = "internal-data"

    login_session(client, user_id=4)
    set_current_user(integrations_routes, {"id": 4, "email": "u@tp", "role": "user"})
    conn = set_connection(
        integrations_routes,
        [{"contains": "INSERT INTO integration_logs"}],
    )
    monkeypatch.setattr(integrations_routes.requests, "get", lambda *_args, **_kwargs: DummyResponse())
    response = client.post("/integrations/fetch", data={"target_url": "http://internal-mock/metadata"})
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "internal-data" in text
    assert conn.commit_count == 1


def test_integrations_fetch_handles_request_error(client, login_session, set_current_user, set_connection, monkeypatch):
    login_session(client, user_id=4)
    set_current_user(integrations_routes, {"id": 4, "email": "u@tp", "role": "user"})
    set_connection(
        integrations_routes,
        [{"contains": "INSERT INTO integration_logs"}],
    )

    def raise_error(*_args, **_kwargs):
        raise RuntimeError("network-fail")

    monkeypatch.setattr(integrations_routes.requests, "get", raise_error)
    response = client.post("/integrations/fetch", data={"target_url": "http://x"})
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "network-fail" in text


def test_integrations_logs_redirect_when_user_missing(client, login_session, set_current_user):
    login_session(client, user_id=4)
    set_current_user(integrations_routes, None)
    response = client.get("/integrations/logs", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/login")


def test_integrations_logs_success(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=4)
    set_current_user(integrations_routes, {"id": 4, "email": "u@tp", "role": "user"})
    set_connection(
        integrations_routes,
        [
            {
                "contains": "FROM integration_logs",
                "fetchall": [(1, "http://a", "status=200", "2026-04-09")],
            }
        ],
    )
    response = client.get("/integrations/logs")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "http://a" in text
    assert "status=200" in text


def test_import_xml_get(client, login_session, set_current_user):
    login_session(client, user_id=5)
    set_current_user(imports_routes, {"id": 5, "email": "u@tp", "role": "user"})
    response = client.get("/imports/xml")
    assert response.status_code == 200
    assert "Import XML" in response.get_data(as_text=True)


def test_import_xml_requires_payload(client, login_session, set_current_user):
    login_session(client, user_id=5)
    set_current_user(imports_routes, {"id": 5, "email": "u@tp", "role": "user"})
    response = client.post("/imports/xml", data={"xml_payload": ""})
    assert response.status_code == 200
    assert "Wklej treść XML." in response.get_data(as_text=True)


def test_import_xml_success(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=5)
    set_current_user(imports_routes, {"id": 5, "email": "u@tp", "role": "user"})
    conn = set_connection(imports_routes, [{"contains": "INSERT INTO import_jobs"}])
    payload = "<root><reporter>bot</reporter><title>T</title><body>B</body></root>"
    response = client.post("/imports/xml", data={"xml_payload": payload})
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "reporter=bot" in text
    assert "title=T" in text
    assert conn.commit_count == 1


def test_import_xml_parse_error(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=5)
    set_current_user(imports_routes, {"id": 5, "email": "u@tp", "role": "user"})
    set_connection(imports_routes, [{"contains": "INSERT INTO import_jobs"}])
    response = client.post("/imports/xml", data={"xml_payload": "<root>"})
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "error=" in text


def test_import_logs_redirect_when_user_missing(client, login_session, set_current_user):
    login_session(client, user_id=5)
    set_current_user(imports_routes, None)
    response = client.get("/imports/logs", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/login")


def test_import_logs_success(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=5)
    set_current_user(imports_routes, {"id": 5, "email": "u@tp", "role": "user"})
    set_connection(
        imports_routes,
        [{"contains": "FROM import_jobs", "fetchall": [(1, "xml", "ok", "2026-04-09")]}],
    )
    response = client.get("/imports/logs")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "ok" in text


def test_backup_restore_get(client, login_session, set_current_user):
    login_session(client, user_id=6)
    set_current_user(backups_routes, {"id": 6, "email": "u@tp", "role": "user"})
    response = client.get("/backups/restore")
    assert response.status_code == 200
    assert "Restore backup" in response.get_data(as_text=True)


def test_backup_restore_rejects_missing_fields(client, login_session, set_current_user):
    login_session(client, user_id=6)
    set_current_user(backups_routes, {"id": 6, "email": "u@tp", "role": "user"})
    response = client.post("/backups/restore", data={"backup_name": "", "payload_b64": ""})
    assert response.status_code == 200
    assert "Podaj nazwę backupu i payload Base64." in response.get_data(as_text=True)


def test_backup_restore_success(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=6)
    set_current_user(backups_routes, {"id": 6, "email": "u@tp", "role": "user"})
    conn = set_connection(backups_routes, [{"contains": "INSERT INTO backup_jobs"}])
    payload = base64.b64encode(pickle.dumps({"kind": "backup"})).decode("ascii")
    response = client.post(
        "/backups/restore",
        data={"backup_name": "daily-01", "payload_b64": payload},
    )
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Typ obiektu" in text
    assert "dict" in text
    assert "backup" in text
    assert conn.commit_count == 1


def test_backup_restore_error(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=6)
    set_current_user(backups_routes, {"id": 6, "email": "u@tp", "role": "user"})
    set_connection(backups_routes, [{"contains": "INSERT INTO backup_jobs"}])
    response = client.post(
        "/backups/restore",
        data={"backup_name": "daily-02", "payload_b64": "%%%"},
    )
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Błąd" in text


def test_backup_logs_redirect_when_user_missing(client, login_session, set_current_user):
    login_session(client, user_id=6)
    set_current_user(backups_routes, None)
    response = client.get("/backups/logs", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/login")


def test_backup_logs_success(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=6)
    set_current_user(backups_routes, {"id": 6, "email": "u@tp", "role": "user"})
    set_connection(
        backups_routes,
        [{"contains": "FROM backup_jobs", "fetchall": [(1, "d1", "type=dict", "2026-04-09")]}],
    )
    response = client.get("/backups/logs")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "type=dict" in text
