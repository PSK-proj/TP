from __future__ import annotations

"""Runtime configuration loading for the web application."""

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote_plus


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings used by the application."""

    app_host: str
    app_port: int
    secret_key: str
    database_url: str
    internal_mock_base_url: str


def _read_secret(path: str) -> str:
    """Read and trim secret value from file path."""
    if not path:
        return ""
    secret_path = Path(path)
    if not secret_path.exists():
        return ""
    return secret_path.read_text(encoding="utf-8").strip()


def _build_database_url() -> str:
    """Build database URL from explicit URL or DB_* environment variables."""
    explicit_url = os.getenv("DATABASE_URL", "").strip()
    if explicit_url:
        return explicit_url

    db_host = os.getenv("DB_HOST", "db")
    db_port = os.getenv("DB_PORT", "5432")
    db_name = os.getenv("DB_NAME", "tp_lab")
    db_user = os.getenv("DB_USER", "tp_user")
    db_password = os.getenv("DB_PASSWORD", "").strip()
    if not db_password:
        db_password = _read_secret(os.getenv("DB_PASSWORD_FILE", ""))
    if not db_password:
        raise RuntimeError("Missing database password. Set DB_PASSWORD or DB_PASSWORD_FILE.")

    user_part = quote_plus(db_user)
    pass_part = quote_plus(db_password)
    return f"postgresql://{user_part}:{pass_part}@{db_host}:{db_port}/{db_name}"


def load_settings() -> Settings:
    """Load all runtime settings from environment variables."""
    return Settings(
        app_host=os.getenv("APP_HOST", "0.0.0.0"),
        app_port=int(os.getenv("APP_PORT", "8080")),
        secret_key=os.getenv("SECRET_KEY", "change-me-in-local-env"),
        database_url=_build_database_url(),
        internal_mock_base_url=os.getenv("INTERNAL_MOCK_BASE_URL", "http://internal-mock:9090"),
    )
