from __future__ import annotations

import routes.admin as admin_routes


def test_admin_dashboard_redirects_non_admin(client, login_session, set_current_user):
    login_session(client, user_id=4)
    set_current_user(admin_routes, {"id": 4, "email": "u@tp.local", "role": "user"})
    response = client.get("/admin/", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/profile")


def test_admin_dashboard_success(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=1)
    set_current_user(admin_routes, {"id": 1, "email": "admin@tp.local", "role": "admin"})
    set_connection(
        admin_routes,
        [
            {"contains": "status = 'open'", "fetchone": (3,)},
            {"contains": "status = 'in_progress'", "fetchone": (2,)},
            {"contains": "status = 'resolved'", "fetchone": (5,)},
            {"contains": "FROM integration_logs", "fetchone": (9,)},
            {"contains": "FROM backup_jobs", "fetchone": (4,)},
            {"contains": "FROM audit_logs", "fetchone": (10,)},
        ],
    )
    response = client.get("/admin/")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Panel administratora" in text
    assert ">10<" in text


def test_admin_audit_logs_success(client, login_session, set_current_user, set_connection):
    login_session(client, user_id=1)
    set_current_user(admin_routes, {"id": 1, "email": "admin@tp.local", "role": "admin"})
    set_connection(
        admin_routes,
        [
            {"contains": "COUNT(*)", "fetchone": (1,)},
            {
                "contains": "FROM audit_logs a",
                "fetchall": [(1, "admin@tp.local", "backup.restore", "backup_job", 7, "ok", "2026-04-11")],
            },
        ],
    )
    response = client.get("/admin/audit")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "backup.restore" in text
    assert "backup_job#7" in text
