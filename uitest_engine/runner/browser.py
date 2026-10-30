"""Hardened Playwright Browser session launcher with zero-egress enforcement."""

import tempfile
import os
from pathlib import Path
from typing import Tuple, List
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from uitest_engine.config import BrowserConfig, NetworkPolicy
from uitest_engine.security.egress_guard import EgressGuard


# Hardened air-gapped Chromium launch arguments
HARDENED_CHROMIUM_ARGS = [
    "--disable-background-networking",
    "--disable-sync",
    "--disable-default-apps",
    "--disable-extensions",
    "--safebrowsing-disable-download-protection",
    "--disable-component-update",
    "--no-default-browser-check",
    "--disable-features=Translate,OptimizationHints,MediaRouter,CalculateNativeWinOcclusion",
    "--mute-audio",
    "--no-first-run",
    "--password-store=basic",
]


class BrowserSession:
    """Manages an isolated, air-gapped headless browser lifecycle."""

    def __init__(self, browser_config: BrowserConfig, network_policy: NetworkPolicy, artifacts_dir: Path):
        self.browser_config = browser_config
        self.network_policy = network_policy
        self.artifacts_dir = artifacts_dir
        self.playwright = None
        self.browser: Browser = None
        self.context: BrowserContext = None
        self.egress_guard: EgressGuard = None
        self.console_logs: List[str] = []
        self.page_errors: List[str] = []

    async def start(self) -> Tuple[BrowserContext, EgressGuard]:
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        self.playwright = await async_playwright().start()

        # Launch version-pinned chromium with dropped features and telemetry
        self.browser = await self.playwright.chromium.launch(
            headless=self.browser_config.headless,
            slow_mo=self.browser_config.slow_mo_ms,
            args=HARDENED_CHROMIUM_ARGS,
        )

        record_video_dir = str(self.artifacts_dir / "videos") if self.browser_config.record_video else None

        # Create isolated browser context (throwaway profile)
        self.context = await self.browser.new_context(
            viewport={
                "width": self.browser_config.viewport_width,
                "height": self.browser_config.viewport_height,
            },
            record_video_dir=record_video_dir,
            ignore_https_errors=True,  # Local dev self-signed certs
            locale="en-US",
            timezone_id="UTC",
        )

        # Attach air-gapped network egress guard
        if self.network_policy.default_deny:
            self.egress_guard = EgressGuard(
                allowed_hosts=self.network_policy.allowed_hosts,
                blocked_hosts=self.network_policy.blocked_hosts,
                block_metadata=self.network_policy.block_cloud_metadata,
            )
            await self.egress_guard.attach_to_context(self.context)

        # Enable Playwright tracing for forensic replay
        if self.browser_config.record_trace:
            await self.context.tracing.start(screenshots=True, snapshots=True, sources=True)

        return self.context, self.egress_guard

    async def new_page(self) -> Page:
        page = await self.context.new_page()

        # Capture console outputs & unhandled errors for reporting
        page.on("console", lambda msg: self.console_logs.append(f"[{msg.type}] {msg.text}"))
        page.on("pageerror", lambda err: self.page_errors.append(str(err)))

        return page

    async def stop(self, trace_path: Path = None):
        if self.context and self.browser_config.record_trace and trace_path:
            trace_path.parent.mkdir(parents=True, exist_ok=True)
            await self.context.tracing.stop(path=str(trace_path))

        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
