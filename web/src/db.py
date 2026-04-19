from __future__ import annotations

"""Database connection helpers for the application."""

from contextlib import contextmanager
from typing import Iterator

import psycopg

from settings import load_settings


@contextmanager
def get_connection() -> Iterator[psycopg.Connection]:
    """Yield a psycopg connection using current application settings."""
    settings = load_settings()
    conn = psycopg.connect(settings.database_url)
    try:
        yield conn
    finally:
        conn.close()
