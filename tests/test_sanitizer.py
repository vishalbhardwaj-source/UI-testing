"""Self-tests for the sanitizer component."""

from uitest_engine.security.sanitizer import Sanitizer


def test_sanitizer_bearer_token():
    raw = "Request failed with Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
    cleaned = Sanitizer.sanitize_string(raw)
    assert "[REDACTED_TOKEN]" in cleaned or "[REDACTED_JWT]" in cleaned
    assert "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9" not in cleaned


def test_sanitizer_canary_leak():
    raw = "User entered secret token: CANARY-SECRET999888 into field"
    cleaned = Sanitizer.sanitize_string(raw)
    assert "CANARY-SECRET999888" not in cleaned
    assert "[REDACTED_CANARY]" in cleaned


def test_sanitizer_dict_redaction():
    data = {
        "username": "test_user",
        "password": "SuperSecretPassword123!",
        "api_key": "sk-live-999333",
        "nested": {
            "token": "tok_xyz_123"
        }
    }
    cleaned = Sanitizer.sanitize_dict(data)
    assert cleaned["username"] == "test_user"
    assert cleaned["password"] == "[REDACTED]"
    assert cleaned["api_key"] == "[REDACTED]"
    assert cleaned["nested"]["token"] == "[REDACTED]"
