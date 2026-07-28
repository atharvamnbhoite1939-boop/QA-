# Debugging Flaky Login Tests

## Problems in the original tests

| Problem | Why it is flaky | Reliable fix |
| --- | --- | --- |
| Hard-coded URL, users, and password | Credentials differ between environments and can expire or be locked. | Read test-only values from environment variables or a secret manager. |
| `page.goto()` has no readiness strategy | The document may load before the SPA login form or dashboard is interactive. | Wait for the specific form/dashboard controls with Playwright `expect` assertions. |
| Click followed immediately by `assert page.url == ...` | Navigation and post-login redirects happen asynchronously. | Use `expect(page).to_have_url(..., timeout=...)`. |
| Immediate `is_visible()` assertion | It returns immediately and does not wait for dynamic dashboard content. | Use `expect(locator).to_be_visible()`. |
| No 2FA path | A 2FA challenge changes the flow, causing a dashboard assertion timeout. | Use dedicated non-2FA test accounts, or inject a short-lived test code from secret storage. |
| `locator(...).all()` before projects load | It returns the elements that exist at that instant—often an empty/incomplete list. | Wait for a loading indicator to disappear and for a card to become visible. |
| Matching visible text containing `Company2` | Text can change, be truncated on mobile, or appear in unrelated project metadata. | Assert an application-owned stable `data-tenant-id` value or validate through the API. |
| Default browser/viewport | CI browser versions, headless mode, screen size, and timing differ from local. | Run a browser/device matrix with controlled viewports and explicit timeouts. |
| No diagnostic artifacts | A failed CI job has little evidence for root-cause analysis. | Capture screenshots, traces, video, console logs, and request failures on failure. |
| Browser cleanup only on happy path | A failure can leave resources open and affect later tests. | Use pytest Playwright fixtures so contexts and browsers are cleaned up automatically. |

## Why CI fails when local succeeds

CI machines often have less CPU, no warmed browser cache, variable network latency, and parallel jobs that compete for shared test data. Headless rendering can also schedule page work differently. An assertion that runs immediately after a click may happen before client-side rendering, token exchange, tenant data loading, or a redirect completes. The corrected tests wait for observable user outcomes rather than fixed timing assumptions.

## Implementation notes

- Replace the example accessible labels and `data-testid` values with the stable selectors implemented by the application.
- Configure a non-production test account; do not place passwords or one-time codes in Git.
- Use `TEST_2FA_CODE` only as a short-lived CI secret. A non-2FA automation user is normally safer and more reliable.
- Add Playwright tracing to CI for richer failure investigation: `pytest --tracing retain-on-failure` when using the pytest-playwright plugin, or enable tracing through the fixture configuration.
