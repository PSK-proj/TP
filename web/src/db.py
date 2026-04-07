from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import psycopg

from settings import load_settings


@contextmanager
def get_connection() -> Iterator[psycopg.Connection]:
    settings = load_settings()
    conn = psycopg.connect(settings.database_url)
    try:
        yield conn
    finally:
        conn.close()
