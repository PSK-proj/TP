from __future__ import annotations

"""Authentication and account management routes."""

import psycopg
from flask import flash, redirect, render_template, request, url_for

from auth_state import clear_login, current_user, login_required, set_login
from db import get_connection
from routes import auth_bp


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new user account and start session on success."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not email or len(password) < 4:
            flash("Podaj email i hasło min. 4 znaki.")
            return render_template("auth/register.html", email=email)

        try:
            with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO users (email, password_hash, role) VALUES (%s, %s, %s) RETURNING id",
                        (email, password, "user"),
                    )
                    user_id = cur.fetchone()[0]
                conn.commit()
        except psycopg.errors.UniqueViolation:
            flash("Konto z tym adresem już istnieje.")
            return render_template("auth/register.html", email=email)

        set_login(user_id)
        return redirect(url_for("auth.profile"))

    return render_template("auth/register.html", email="")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate user using email and password."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, password_hash FROM users WHERE email = %s",
                    (email,),
                )
                row = cur.fetchone()

        if row and row[1] == password:
            set_login(row[0])
            return redirect(url_for("auth.profile"))

        flash("Błędny email lub hasło.")
        return render_template("auth/login.html", email=email)

    return render_template("auth/login.html", email="")


@auth_bp.get("/logout")
def logout():
    """Clear session and redirect to start page."""
    clear_login()
    return redirect(url_for("public.home"))


@auth_bp.route("/reset", methods=["GET", "POST"])
def reset():
    """Generate and persist password reset token."""
    token = ""
    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        if email:
            token = f"reset-{email.split('@')[0]}"
            with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE users SET reset_token = %s WHERE email = %s",
                        (token, email),
                    )
                conn.commit()
            if token:
                flash(f"Token resetu: {token}")
        else:
            flash("Podaj email.")

    return render_template("auth/reset.html", email=email, token=token)


@auth_bp.route("/reset/confirm", methods=["GET", "POST"])
def reset_confirm():
    """Set a new password using email and reset token."""
    email = request.args.get("email", "").strip().lower()
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        token = request.form.get("token", "").strip()
        new_password = request.form.get("new_password", "")
        if not email or not token or len(new_password) < 4:
            flash("Podaj poprawne dane.")
            return render_template("auth/reset_confirm.html", email=email)

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, reset_token FROM users WHERE email = %s",
                    (email,),
                )
                row = cur.fetchone()
                if not row or row[1] != token:
                    flash("Nieprawidłowy token.")
                    return render_template("auth/reset_confirm.html", email=email)

                cur.execute(
                    "UPDATE users SET password_hash = %s WHERE id = %s",
                    (new_password, row[0]),
                )
            conn.commit()

        flash("Hasło zostało zmienione.")
        return redirect(url_for("auth.login"))

    return render_template("auth/reset_confirm.html", email=email)


@auth_bp.get("/profile")
@login_required
def profile():
    """Render profile page for authenticated user."""
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))
    return render_template("auth/profile.html", user=user)
