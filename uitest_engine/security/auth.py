"""Secure authentication and session storage state reuse."""

import json
import os
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field


class AuthCredentials(BaseModel):
    username: str
    password: str
    login_url: Optional[str] = None
    username_selector: str = "input[type='email'], input[name='email'], input[name='username'], input[placeholder*='email' i], input[placeholder*='user' i]"
    password_selector: str = "input[type='password'], input[name='password']"
    submit_selector: str = "button[type='submit'], button:has-text('Sign In'), button:has-text('Log In'), button:has-text('Login')"
    success_selector: Optional[str] = None


class AuthManager:
    """Handles secure credential retrieval and authenticated storage state caching."""

    @classmethod
    def load_credentials(cls, auth_file: Optional[Path] = None) -> Optional[AuthCredentials]:
        """Loads credentials from file or environment variables without writing to disk."""
        # 1. Check explicit or default .secrets/auth.json
        target_file = auth_file or Path(".secrets/auth.json")
        if target_file.exists():
            try:
                with open(target_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return AuthCredentials(**data)
            except Exception:
                pass

        # 2. Check environment variables
        username = os.environ.get("UI_TEST_USERNAME")
        password = os.environ.get("UI_TEST_PASSWORD")
        if username and password:
            return AuthCredentials(
                username=username,
                password=password,
                login_url=os.environ.get("UI_TEST_LOGIN_URL"),
            )

        return None

    @classmethod
    async def perform_login(
        cls,
        context,
        creds: AuthCredentials,
        base_url: str,
        storage_state_path: Path,
    ) -> bool:
        """Executes the login journey and persists session cookies/storage to git-ignored state."""
        page = await context.new_page()
        login_url = creds.login_url or f"{base_url.rstrip('/')}/login"
        
        try:
            await page.goto(login_url, wait_until="domcontentloaded", timeout=15000)

            # Fill username
            u_field = page.locator(creds.username_selector).first
            await u_field.wait_for(state="visible", timeout=8000)
            await u_field.fill(creds.username)

            # Fill password
            p_field = page.locator(creds.password_selector).first
            await p_field.wait_for(state="visible", timeout=8000)
            await p_field.fill(creds.password)

            # Click submit
            s_btn = page.locator(creds.submit_selector).first
            await s_btn.wait_for(state="visible", timeout=8000)
            await s_btn.click()

            # Wait for navigation / success selector
            if creds.success_selector:
                await page.locator(creds.success_selector).first.wait_for(state="visible", timeout=12000)
            else:
                await page.wait_for_timeout(1000)

            # Save authenticated storage state (cookies, local storage, session tokens)
            storage_state_path.parent.mkdir(parents=True, exist_ok=True)
            await context.storage_state(path=str(storage_state_path))
            return True

        except Exception as e:
            return False
        finally:
            await page.close()
