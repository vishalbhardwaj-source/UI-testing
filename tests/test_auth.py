"""Unit tests for AuthManager and credential loading."""

from pathlib import Path
from uitest_engine.security.auth import AuthManager, AuthCredentials


def test_load_credentials_from_file(tmp_path):
    secrets_file = tmp_path / "auth.json"
    secrets_file.write_text('{"username": "tester@domain.com", "password": "SecretPassword123"}', encoding="utf-8")

    creds = AuthManager.load_credentials(secrets_file)
    assert creds is not None
    assert creds.username == "tester@domain.com"
    assert creds.password == "SecretPassword123"


def test_load_credentials_from_env(monkeypatch):
    monkeypatch.setenv("UI_TEST_USERNAME", "env_user")
    monkeypatch.setenv("UI_TEST_PASSWORD", "env_pass")

    creds = AuthManager.load_credentials(Path("non_existent_auth.json"))
    assert creds is not None
    assert creds.username == "env_user"
    assert creds.password == "env_pass"
