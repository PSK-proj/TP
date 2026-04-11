from __future__ import annotations

"""Session helpers and access control decorators for authentication state."""

from functools import wraps
from typing import Any, Callable

from flask import flash, redirect, session, url_for

from db import get_connection


def set_login(user_id: int) -> None:
    """Store authenticated user id in session."""
    session["user_id"] = user_id


def clear_login() -> None:
    """Remove authenticated user id from session."""
    session.pop("user_id", None)


def current_user() -> dict[str, Any] | None:
    """Load current user details from session and database."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, email, role FROM users WHERE id = %s",
                (user_id,),
            )
            row = cur.fetchone()
    if not row:
        return None
    return {"id": row[0], "email": row[1], "role": row[2]}


def login_required(view: Callable[..., Any]) -> Callable[..., Any]:
    """Protect routes that require an authenticated session."""
    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


def role_required(*allowed_roles: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Protect routes that require one of selected roles."""
    def decorator(view: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(view)
        def wrapped(*args: Any, **kwargs: Any) -> Any:
            if not session.get("user_id"):
                return redirect(url_for("auth.login"))
            user = current_user()
            if not user:
                return redirect(url_for("auth.login"))
            if user.get("role") not in allowed_roles:
                flash("Brak uprawnień do tej sekcji.")
                return redirect(url_for("auth.profile"))
            return view(*args, **kwargs)

        return wrapped

    return decorator
