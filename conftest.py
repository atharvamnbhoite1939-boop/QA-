import json
import os
import time
from dataclasses import dataclass
from typing import Generator

import pytest
import requests
from dotenv import load_dotenv
from playwright.sync_api import Browser, Page, Playwright, sync_playwright

load_dotenv()


@dataclass(frozen=True)
class Tenant:
    id: str
    token: str
    email: str
    password: str


@dataclass(frozen=True)
class Settings:
    base_url: str
    api_base_url: str
    tenant_a: Tenant
    tenant_b: Tenant


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise pytest.UsageError(f"Missing required environment variable: {name}")
    return value


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings(
        base_url=_required("BASE_URL").rstrip("/"),
        api_base_url=os.getenv("API_BASE_URL", _required("BASE_URL")).rstrip("/"),
        tenant_a=Tenant(_required("TENANT_A_ID"), _required("TENANT_A_TOKEN"), _required("TENANT_A_EMAIL"), _required("TENANT_A_PASSWORD")),
        tenant_b=Tenant(_required("TENANT_B_ID"), _required("TENANT_B_TOKEN"), _required("TENANT_B_EMAIL"), _required("TENANT_B_PASSWORD")),
    )


@pytest.fixture(scope="session")
def api_session() -> Generator[requests.Session, None, None]:
    session = requests.Session()
    session.headers.update({"Accept": "application/json"})
    yield session
    session.close()


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--browserstack", action="store_true", help="Run browser tests via BrowserStack")
    parser.addoption("--device", default="Samsung Galaxy S23", help="BrowserStack device name")


def _browserstack_browser(playwright: Playwright, device: str) -> Browser:
    username = _required("BROWSERSTACK_USERNAME")
    access_key = _required("BROWSERSTACK_ACCESS_KEY")
    capabilities = {
        "browser": "chrome",
        "browser_version": "latest",
        "os": "android",
        "os_version": "13.0",
        "device": device,
        "real_mobile": True,
        "name": "Project creation E2E",
        "build": os.getenv("BROWSERSTACK_BUILD", f"project-e2e-{time.strftime('%Y%m%d')}"),
        "browserstack.username": username,
        "browserstack.accessKey": access_key,
    }
    # BrowserStack's Playwright CDP endpoint uses encoded JSON capabilities.
    endpoint = "wss://cdp.browserstack.com/playwright?caps=" + json.dumps(capabilities)
    return playwright.chromium.connect_over_cdp(endpoint)


@pytest.fixture
def page(request: pytest.FixtureRequest) -> Generator[Page, None, None]:
    with sync_playwright() as playwright:
        if request.config.getoption("--browserstack"):
            browser = _browserstack_browser(playwright, request.config.getoption("--device"))
        else:
            browser = playwright.chromium.launch(headless=os.getenv("HEADED") != "1")
        context = browser.new_context(viewport={"width": 390, "height": 844} if "mobile" in request.keywords else None)
        current_page = context.new_page()
        current_page.set_default_timeout(15_000)
        yield current_page
        context.close()
        browser.close()
