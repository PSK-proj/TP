from __future__ import annotations

"""Helpers for writing centralized administrative audit events."""


def log_admin_action(
    cursor,
    actor_id: int,
    action: str,
    target_type: str,
    target_id: int | None,
    details: str,
) -> None:
    """Insert one audit event into the audit log table."""
    cursor.execute(
        """
        INSERT INTO audit_logs (actor_id, action, target_type, target_id, details)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (actor_id, action[:120], target_type[:80], target_id, details[:4000]),
    )
