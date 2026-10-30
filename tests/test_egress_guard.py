"""Self-tests for the air-gapped egress guard."""

from uitest_engine.security.egress_guard import EgressGuard


def test_egress_guard_allows_localhost():
    guard = EgressGuard(allowed_hosts=["localhost", "127.0.0.1"])
    assert guard.is_url_allowed("http://localhost:3000/dashboard") is True
    assert guard.is_url_allowed("http://127.0.0.1:8000/api/v1/health") is True
    assert guard.is_url_allowed("data:image/png;base64,iVBORw0KGgo=") is True
    assert guard.is_url_allowed("about:blank") is True


def test_egress_guard_blocks_remote_and_metadata():
    guard = EgressGuard(allowed_hosts=["localhost", "127.0.0.1"])
    assert guard.is_url_allowed("https://google.com") is False
    assert guard.is_url_allowed("https://analytics.mixpanel.com/track") is False
    assert guard.is_url_allowed("http://169.254.169.254/latest/meta-data") is False
    assert guard.is_url_allowed("http://metadata.google.internal/computeMetadata/v1") is False
