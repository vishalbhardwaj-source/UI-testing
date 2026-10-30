"""Configuration management and environment profile validation."""

import json
from pathlib import Path
from typing import Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class BrowserConfig(BaseModel):
    headless: bool = True
    viewport_width: int = 1280
    viewport_height: int = 720
    slow_mo_ms: int = 0
    record_video: bool = True
    record_trace: bool = True
    timeout_ms: int = 30000


class NetworkPolicy(BaseModel):
    default_deny: bool = True
    allowed_hosts: List[str] = Field(default_factory=lambda: ["localhost", "127.0.0.1"])
    block_private_ranges: bool = True
    block_cloud_metadata: bool = True
    blocked_hosts: List[str] = Field(
        default_factory=lambda: [
            "169.254.169.254",  # AWS/GCP/Azure instance metadata
            "metadata.google.internal",
        ]
    )


class EnvironmentProfile(BaseModel):
    name: str
    base_url: str
    browser: BrowserConfig = Field(default_factory=BrowserConfig)
    network: NetworkPolicy = Field(default_factory=NetworkPolicy)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if v.lower() in ("prod", "production"):
            raise ValueError("Production environment profile is strictly prohibited by security policy.")
        return v


class SystemConfig(BaseModel):
    default_environment: str = "local_dev"
    environments: Dict[str, EnvironmentProfile] = Field(default_factory=dict)
    reports_dir: str = "reports"
    artifacts_dir: str = "artifacts"
    max_parallel_workers: int = 2
    max_retries_on_failure: int = 1

    @classmethod
    def load_from_file(cls, config_path: Path) -> "SystemConfig":
        if not config_path.exists():
            return cls.create_default()
        with open(config_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls(**data)

    @classmethod
    def create_default(cls) -> "SystemConfig":
        local_dev = EnvironmentProfile(
            name="local_dev",
            base_url="http://localhost:3000",
            browser=BrowserConfig(),
            network=NetworkPolicy(),
        )
        return cls(
            default_environment="local_dev",
            environments={"local_dev": local_dev},
        )
