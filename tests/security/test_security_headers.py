"""Security smoke checks for the public site.

Especially relevant for Black Ore, whose product pitch is SOC 2-grade
security: the marketing site should model the same discipline.

Policy (mirrored by the mock server in mock/server.py):
- REQUIRED on every page — fail if missing:
  X-Content-Type-Options: nosniff, clickjacking protection
  (X-Frame-Options or CSP frame-ancestors), and HSTS on https.
- ADVISORY — logged and attached to Allure, but not failing:
  Content-Security-Policy, Referrer-Policy, Permissions-Policy.
- The Server header must not advertise software versions.
- Error pages must not leak stack traces or framework internals.

Headers are read from the real browser navigation response, so bot
protection on the live site does not skew results.
"""

import json
import re

import allure
import pytest

from pages.site_page import SitePage
from utilities.logger import get_logger

log = get_logger("security")

# Representative sample: the highest-traffic page plus one deep page.
# Headers are set site-wide (CDN/edge), so two routes catch config drift
# without re-checking all eleven.
SAMPLE_PAGES = [
    {"name": "home", "path": "/"},
    {"name": "pricing", "path": "/pricing"},
]
IDS = [p["name"] for p in SAMPLE_PAGES]

ADVISORY_HEADERS = ["content-security-policy", "referrer-policy", "permissions-policy"]

STACK_TRACE_RE = re.compile(
    r"Traceback \(most recent call last\)|"
    r"\bat [\w$.]+ \([\w./-]+:\d+:\d+\)|"     # JS stack frame
    r"(?:Exception|Error) in .+ line \d+|"
    r"django\.|flask\.|werkzeug\.|com\.[a-z]+\.[A-Z]\w+Exception",
)


@pytest.mark.security
@allure.feature("Security")
@allure.story("Response headers")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.parametrize("entry", SAMPLE_PAGES, ids=IDS)
def test_security_headers_are_present(page, base_url, entry):
    allure.dynamic.title(f"{entry['name']}: hardened response headers")
    site = SitePage(page, entry["path"], entry["name"]).open()
    headers = {k.lower(): v for k, v in site.response.headers.items()}
    allure.attach(
        json.dumps(headers, indent=2),
        name="response-headers",
        attachment_type=allure.attachment_type.JSON,
    )

    missing = []
    if "x-content-type-options" not in headers:
        missing.append("X-Content-Type-Options: nosniff")
    csp = headers.get("content-security-policy", "")
    if "x-frame-options" not in headers and "frame-ancestors" not in csp:
        missing.append("clickjacking protection (X-Frame-Options or "
                       "CSP frame-ancestors)")
    if base_url.startswith("https") and "strict-transport-security" not in headers:
        missing.append("Strict-Transport-Security")

    advisories = [h for h in ADVISORY_HEADERS if h not in headers]
    if advisories:
        log.info("%s: advisory headers absent: %s",
                 entry["path"], ", ".join(advisories))

    assert not missing, (
        f"{entry['path']} is missing required security headers:\n- "
        + "\n- ".join(missing)
    )


@pytest.mark.security
@allure.feature("Security")
@allure.story("Information disclosure")
@allure.title("Server header does not advertise software versions")
@allure.severity(allure.severity_level.NORMAL)
def test_server_header_hides_versions(page, base_url):
    site = SitePage(page, "/", "home").open()
    server = site.response.headers.get("server", "")
    log.info("Server header: %r", server)
    assert not re.search(r"\d+\.\d+", server), (
        f"Server header leaks a software version: {server!r} — "
        f"version disclosure helps attackers target known CVEs"
    )


@pytest.mark.security
@allure.feature("Security")
@allure.story("Information disclosure")
@allure.title("Error pages do not leak stack traces")
@allure.severity(allure.severity_level.CRITICAL)
def test_error_pages_do_not_leak_internals(page, base_url):
    response = page.request.get(
        f"{base_url}/definitely-not-a-real-page-000", max_redirects=5
    )
    body = response.text()
    log.info("Bogus path returned HTTP %d (%d bytes)", response.status, len(body))
    assert response.status in (301, 302, 308, 404, 410), (
        f"Unknown path should 404 (or redirect), got HTTP {response.status}"
    )
    leak = STACK_TRACE_RE.search(body)
    assert not leak, (
        f"Error page leaks implementation internals: {leak.group(0)!r}"
    )
