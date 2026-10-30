"""Self-tests for configuration and fail-closed validation."""

import pytest
from uitest_engine.config import EnvironmentProfile, SystemConfig


def test_production_profile_strictly_prohibited():
    with pytest.raises(ValueError, match="Production environment profile is strictly prohibited"):
        EnvironmentProfile(name="production", base_url="https://prod.app.com")

    with pytest.raises(ValueError, match="Production environment profile is strictly prohibited"):
        EnvironmentProfile(name="prod", base_url="https://prod.internal")


def test_valid_profile_creation():
    prof = EnvironmentProfile(name="staging_test", base_url="http://127.0.0.1:8000")
    assert prof.name == "staging_test"
    assert "localhost" in prof.network.allowed_hosts
