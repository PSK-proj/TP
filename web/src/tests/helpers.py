from __future__ import annotations

from contextlib import contextmanager


class ScriptedCursor:
    def __init__(self, script: list[dict]):
        self.script = list(script)
        self.index = 0
        self.history: list[tuple[str, object]] = []
        self.last_item: dict = {}

    def execute(self, query: str, params=None):
        self.history.append((query, params))
        if self.index < len(self.script):
            item = self.script[self.index]
        else:
            item = {}
        self.index += 1
        self.last_item = item
        contains = item.get("contains")
        if contains and contains not in query:
            raise AssertionError(f"Query does not contain expected fragment: {contains}")
        expected_params = item.get("params")
        if expected_params is not None and expected_params != params:
            raise AssertionError(f"Params mismatch. expected={expected_params} got={params}")
        if "raise" in item:
            raise item["raise"]

    def fetchone(self):
        return self.last_item.get("fetchone")

    def fetchall(self):
        return self.last_item.get("fetchall", [])

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class ScriptedConnection:
    def __init__(self, script: list[dict]):
        self.cursor_obj = ScriptedCursor(script)
        self.commit_count = 0
        self.closed = False

    def cursor(self):
        return self.cursor_obj

    def commit(self):
        self.commit_count += 1

    def close(self):
        self.closed = True


def make_get_connection(connection: ScriptedConnection):
    @contextmanager
    def _get_connection():
        yield connection

    return _get_connection
