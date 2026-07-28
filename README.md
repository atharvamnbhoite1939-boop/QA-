# Project creation end-to-end test

This test validates that a project created with the API is shown in the web UI, is usable at a mobile viewport/BrowserStack device, and is isolated from another tenant.

## Documentation

- [Test plan](docs/test-plan.md)
- [Test data and secret handling](docs/test-data.md)
- [Testing approach](docs/testing-approach.md)
- [Test execution report](docs/test-execution-report.md)

## Setup

1. Install Python 3.11+ and create a virtual environment.
2. Run `pip install -r requirements.txt` then `playwright install chromium`.
3. Copy `.env.example` to `.env` and set real, short-lived test credentials. Use dedicated test tenants, never production customer credentials.
4. Update `login()` and the project locators in `tests/test_project_creation_flow.py` to match your app's routes and accessible labels. Confirm whether project deletion is `DELETE /api/v1/projects/{id}`; adjust if your cleanup endpoint differs.

## Run

Desktop Chromium:

```powershell
pytest tests/test_project_creation_flow.py -v
```

Local mobile-sized viewport:

```powershell
pytest tests/test_project_creation_flow.py -m mobile -v
```

BrowserStack Android device (requires BrowserStack credentials in `.env`):

```powershell
pytest tests/test_project_creation_flow.py -m mobile --browserstack --device "Samsung Galaxy S23" -v
```

Run the BrowserStack job again with another supported device, for example `--device "iPhone 15"`. In CI, make those device names a matrix to cover Android Chrome and iOS Safari.

## Design notes

- Tokens and tenant IDs stay in environment variables. Every name and idempotency key is unique, preventing conflicts between parallel test runs.
- API requests retry transient server/network failures; UI assertions allow slower eventual consistency without fixed sleeps.
- The test uses a second tenant both through the API and UI to confirm authorization boundaries. A `403` or `404` is acceptable for the direct access attempt.
- Cleanup executes in `finally`, even if a UI assertion fails. Keep an environment-specific cleanup policy if deleting production-like data is restricted.
