"""Scenario Executor: Executes generated path actions against the live browser."""

import time
import base64
from pathlib import Path
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from uitest_engine.graph.models import GeneratedTestPath, StepAction, ActionType
from uitest_engine.runner.browser import BrowserSession
from uitest_engine.security.sanitizer import Sanitizer


class StepExecutionResult(BaseModel):
    action_type: str
    description: str
    status: str  # PASS / FAIL
    duration_ms: float
    error_message: Optional[str] = None
    screenshot_b64: Optional[str] = None


class PathExecutionResult(BaseModel):
    path_id: str
    path_type: str
    description: str
    status: str  # PASS / FAIL / FLAKY
    duration_ms: float
    step_results: List[StepExecutionResult] = Field(default_factory=list)
    console_logs: List[str] = Field(default_factory=list)
    page_errors: List[str] = Field(default_factory=list)
    egress_violations: List[Dict[str, Any]] = Field(default_factory=list)
    trace_path: Optional[str] = None


class ScenarioExecutor:
    """Executes a GeneratedTestPath against an active Playwright page."""

    def __init__(self, session: BrowserSession, artifacts_dir: Path):
        self.session = session
        self.artifacts_dir = artifacts_dir

    async def execute_path(self, path: GeneratedTestPath, base_url: str = "") -> PathExecutionResult:
        page = await self.session.new_page()
        start_time = time.time()
        step_results = []
        overall_status = "PASS"

        for action in path.actions:
            step_start = time.time()
            step_status = "PASS"
            error_msg = None
            screenshot_b64 = None

            try:
                await self._execute_action(page, action, base_url)
                # Take screenshot on key milestone actions or assertions
                if action.action_type in (ActionType.ASSERT_STEP, ActionType.CLICK_SUBMIT, ActionType.ASSERT_ERROR):
                    screenshot_bytes = await page.screenshot(type="jpeg", quality=60)
                    screenshot_b64 = base64.b64encode(screenshot_bytes).decode("utf-8")
            except Exception as e:
                step_status = "FAIL"
                overall_status = "FAIL"
                error_msg = Sanitizer.sanitize_string(str(e))
                # Take error screenshot
                try:
                    screenshot_bytes = await page.screenshot(type="jpeg", quality=60)
                    screenshot_b64 = base64.b64encode(screenshot_bytes).decode("utf-8")
                except Exception:
                    pass

            duration = (time.time() - step_start) * 1000
            step_results.append(
                StepExecutionResult(
                    action_type=action.action_type.value,
                    description=action.description,
                    status=step_status,
                    duration_ms=round(duration, 2),
                    error_message=error_msg,
                    screenshot_b64=screenshot_b64,
                )
            )

            # Fail closed on path break
            if step_status == "FAIL":
                break

        total_duration = (time.time() - start_time) * 1000
        trace_file = self.artifacts_dir / f"{path.path_id}.zip"

        return PathExecutionResult(
            path_id=path.path_id,
            path_type=path.path_type.value,
            description=path.description,
            status=overall_status,
            duration_ms=round(total_duration, 2),
            step_results=step_results,
            console_logs=list(self.session.console_logs),
            page_errors=list(self.session.page_errors),
            egress_violations=list(self.session.egress_guard.violations if self.session.egress_guard else []),
            trace_path=str(trace_file),
        )

    async def _execute_action(self, page, action: StepAction, base_url: str):
        if action.action_type == ActionType.NAVIGATE:
            url = action.value
            if base_url and not url.startswith("http"):
                url = f"{base_url.rstrip('/')}/{url.lstrip('/')}"
            await page.goto(url, wait_until="domcontentloaded", timeout=15000)

        elif action.action_type == ActionType.FILL_FIELD:
            locator = page.locator(action.target_selector).first
            await locator.wait_for(state="visible", timeout=10000)
            tag_name = await locator.evaluate("el => el.tagName.toLowerCase()")
            input_type = await locator.evaluate("el => (el.type || '').toLowerCase()")

            if input_type == "checkbox":
                if action.value:
                    await locator.check()
                else:
                    await locator.uncheck()
            elif input_type == "radio":
                await locator.check()
            elif tag_name == "select":
                await locator.select_option(str(action.value))
            elif input_type == "file":
                if action.value:
                    await locator.set_input_files(action.value)
            else:
                await locator.fill(str(action.value or ""))

        elif action.action_type in (ActionType.CLICK_NEXT, ActionType.CLICK_BACK, ActionType.CLICK_SUBMIT):
            # Prefer the visible instance of the button (e.g. Next on Step 2 vs hidden Next on Step 1)
            btn = page.locator(action.target_selector).locator("visible=true").first
            await btn.wait_for(state="visible", timeout=10000)
            await btn.click()
            await page.wait_for_timeout(300)  # Brief tick for local transition

        elif action.action_type == ActionType.DOUBLE_CLICK_SUBMIT:
            btn = page.locator(action.target_selector).locator("visible=true").first
            await btn.wait_for(state="visible", timeout=10000)
            await btn.dblclick()
            await page.wait_for_timeout(300)

        elif action.action_type == ActionType.ASSERT_STEP:
            if action.target_selector:
                el = page.locator(action.target_selector).first
                await el.wait_for(state="visible", timeout=10000)

        elif action.action_type == ActionType.ASSERT_ERROR:
            # Check for standard validation signals: error text, aria-invalid="true", or disabled next button
            # We check if an invalid state is reflected
            has_aria_invalid = await page.locator("[aria-invalid='true'], .error, [role='alert'], :invalid").count() > 0
            if not has_aria_invalid:
                # Also acceptable: next/submit button is disabled
                btn_disabled = await page.locator("button:disabled").count() > 0
                if not btn_disabled:
                    # Give it a short chance to render validation
                    await page.wait_for_timeout(500)
                    has_aria_invalid = await page.locator("[aria-invalid='true'], .error, [role='alert'], :invalid, button:disabled").count() > 0
                    if not has_aria_invalid:
                        raise AssertionError(f"Expected validation error or disabled control, but none was detected for {action.description}")

        elif action.action_type == ActionType.RELOAD_PAGE:
            await page.reload(wait_until="domcontentloaded")
