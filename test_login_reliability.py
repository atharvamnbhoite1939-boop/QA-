"""Reliable login and tenant-visibility checks.

Set the test account and (when needed) a one-time 2FA code in .env. Update the
data-testid selectors below to the application-specific stable selectors.
"""

import os
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect


def required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        pytest.skip(f"{name} is not configured for this environment")
    return value


def login(page: Page, base_url: str, email: str, password: str) -> None:
    """Authenticate, handling an optional 2FA challenge without hard-coded secrets."""
    page.goto(f"{base_url.rstrip('/')}/login", wait_until="domcontentloaded")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(password)
    login_button = page.get_by_role("button", name="Sign in")
    expect(login_button).to_be_enabled()
    login_button.click()

    dashboard = page.get_by_test_id("dashboard-page")
    try:
        expect(dashboard).to_be_visible(timeout=8_000)
    except AssertionError:
        # A test account normally should not need 2FA. If it does, inject a
        # short-lived code securely through CI rather than storing it in code.
        code_input = page.get_by_label("Authentication code")
        if not code_input.is_visible():
            raise
        one_time_code = required_env("TEST_2FA_CODE")
        code_input.fill(one_time_code)
        page.get_by_role("button", name="Verify").click()

    expect(page).to_have_url(re.compile(r".*/dashboard(?:[/?#].*)?$"), timeout=30_000)
    expect(dashboard).to_be_visible(timeout=30_000)
    expect(page.get_by_test_id("welcome-message")).to_be_visible()


def test_user_login_is_reliable(page: Page) -> None:
    base_url = required_env("BASE_URL")
    try:
        login(page, base_url, required_env("TENANT_A_EMAIL"), required_env("TENANT_A_PASSWORD"))
    except PlaywrightTimeoutError as error:
        Path("test-results").mkdir(exist_ok=True)
        page.screenshot(path="test-results/login-timeout.png", full_page=True)
        pytest.fail(f"Login did not reach a ready dashboard: {error}")


def test_multi_tenant_access_is_isolated(page: Page) -> None:
    base_url = required_env("BASE_URL")
    tenant_b_id = required_env("TENANT_B_ID")
    login(page, base_url, required_env("TENANT_B_EMAIL"), required_env("TENANT_B_PASSWORD"))

    page.goto(f"{base_url.rstrip('/')}/projects", wait_until="domcontentloaded")
    loading = page.get_by_test_id("project-list-loading")
    expect(loading).to_be_hidden(timeout=30_000)

    cards = page.get_by_test_id("project-card")
    expect(cards.first).to_be_visible(timeout=30_000)
    for index in range(cards.count()):
        # This avoids brittle visual text matching; the application should
        # expose a stable tenant identifier on each authorized project card.
        assert cards.nth(index).get_attribute("data-tenant-id") == tenant_b_id
