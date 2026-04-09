from __future__ import annotations

from pathlib import Path

import pytest

import settings


def clear_settings_env(monkeypatch):
    keys = [
        "DATABASE_URL",
        "DB_HOST",
        "DB_PORT",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD",
        "DB_PASSWORD_FILE",
        "APP_HOST",
        "APP_PORT",
        "SECRET_KEY",
        "INTERNAL_MOCK_BASE_URL",
    ]
    for key in keys:
        monkeypatch.delenv(key, raising=False)


def test_read_secret_returns_empty_for_missing_path(tmp_path):
    assert settings._read_secret("") == ""
    assert settings._read_secret(str(tmp_path / "missing.txt")) == ""


def test_read_secret_returns_trimmed_content(tmp_path):
    secret_file = tmp_path / "db_password.txt"
    secret_file.write_text(" secret-value \n", encoding="utf-8")
    assert settings._read_secret(str(secret_file)) == "secret-value"


def test_build_database_url_prefers_explicit_database_url(monkeypatch):
    clear_settings_env(monkeypatch)
    monkeypatch.setenv("DATABASE_URL", "postgresql://a:b@db:5432/x")
    assert settings._build_database_url() == "postgresql://a:b@db:5432/x"


def test_build_database_url_uses_password_from_env(monkeypatch):
    clear_settings_env(monkeypatch)
    monkeypatch.setenv("DB_HOST", "db.local")
    monkeypatch.setenv("DB_PORT", "15432")
    monkeypatch.setenv("DB_NAME", "tp")
    monkeypatch.setenv("DB_USER", "user+name")
    monkeypatch.setenv("DB_PASSWORD", "p@ss word")
    assert settings._build_database_url() == "postgresql://user%2Bname:p%40ss+word@db.local:15432/tp"


def test_build_database_url_uses_password_file(monkeypatch, tmp_path):
    clear_settings_env(monkeypatch)
    secret_file = tmp_path / "password.txt"
    secret_file.write_text("secret123", encoding="utf-8")
    monkeypatch.setenv("DB_PASSWORD_FILE", str(secret_file))
    result = settings._build_database_url()
    assert result == "postgresql://tp_user:secret123@db:5432/tp_lab"


def test_build_database_url_raises_when_password_missing(monkeypatch):
    clear_settings_env(monkeypatch)
    with pytest.raises(RuntimeError):
        settings._build_database_url()


def test_load_settings_reads_app_values(monkeypatch):
    clear_settings_env(monkeypatch)
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@db:5432/name")
    monkeypatch.setenv("APP_HOST", "127.0.0.1")
    monkeypatch.setenv("APP_PORT", "9000")
    monkeypatch.setenv("SECRET_KEY", "test-secret")
    monkeypatch.setenv("INTERNAL_MOCK_BASE_URL", "http://mock:9001")
    loaded = settings.load_settings()
    assert loaded.app_host == "127.0.0.1"
    assert loaded.app_port == 9000
    assert loaded.secret_key == "test-secret"
    assert loaded.database_url == "postgresql://u:p@db:5432/name"
    assert loaded.internal_mock_base_url == "http://mock:9001"
