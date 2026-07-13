"""Suite-wide pytest configuration.

Lifecycle hooks:
- ``before_all`` — session-scoped autouse fixture (before-all/after-all):
  logs the environment banner, then the closing banner on teardown.
- ``before_each`` — function-scoped autouse fixture (before/after each):
  logs test start and final outcome.
- ``pytest_runtest_makereport`` — on failure, captures a full-page
  screenshot (saved to test-results/ and attached to Allure) and opens a
  deduplicated Linear bug when ``LINEAR_API_KEY`` is set.

Environments: ``--env prod|staging|mock`` (default from ``TEST_ENV``,
falling back to prod). ``mock`` starts a local server that mimics the
pricing page and a ``/health`` API endpoint, so the entire suite can run
with no external network.
"""

import http.server
import json
import os
import re
import threading
from pathlib import Path

import allure
import pytest

from config.environments import ENVIRONMENTS, resolve
from utilities import linear_reporter
from utilities.logger import get_logger

log = get_logger("suite")

MOCK_DIR = Path(__file__).parent / "mock"
SCREENSHOT_DIR = Path(__file__).parent / "test-results"


def pytest_addoption(parser):
    parser.addoption(
        "--env",
        choices=sorted(ENVIRONMENTS),
        default=os.environ.get("TEST_ENV", "prod"),
        help="Environment profile to run against (see config/environments.py)",
    )


# --------------------------------------------------------------------------
# Environment resolution and the mock server
# --------------------------------------------------------------------------

class _MockHandler(http.server.SimpleHTTPRequestHandler):
    """Local stand-in for the product: pricing page plus a /health API."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(MOCK_DIR), **kwargs)

    def do_GET(self):
        if self.path.split("?")[0].rstrip("/") == "/health":
            body = json.dumps({"status": "ok", "service": "black-ore-mock"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def translate_path(self, path):
        if path.split("?")[0].rstrip("/") in ("", "/pricing"):
            return str(MOCK_DIR / "pricing.html")
        return super().translate_path(path)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def env_config(pytestconfig):
    config = resolve(pytestconfig.getoption("--env"))
    if config["name"] != "mock":
        yield config
        return

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _MockHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_address[1]}"
    config["base_url"] = config["base_url"] or url
    config["api_url"] = config["api_url"] or url
    yield config
    server.shutdown()
    thread.join()


@pytest.fixture(scope="session")
def base_url(env_config):
    return env_config["base_url"]


@pytest.fixture(scope="session")
def api_url(env_config):
    if not env_config["api_url"]:
        pytest.skip(f"No API endpoint configured for env {env_config['name']!r}")
    return env_config["api_url"]


@pytest.fixture(scope="session")
def database_url(env_config):
    if not env_config["database_url"]:
        pytest.skip(f"No database configured for env {env_config['name']!r}")
    return env_config["database_url"]


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    executable = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
    if executable:
        browser_type_launch_args = {
            **browser_type_launch_args,
            "executable_path": executable,
        }
    return browser_type_launch_args


# --------------------------------------------------------------------------
# Before-all / after-all and before-each / after-each hooks
# --------------------------------------------------------------------------

@pytest.fixture(scope="session", autouse=True)
def before_all(env_config):
    log.info(
        "=== Suite start | env=%s | base_url=%s | api=%s ===",
        env_config["name"],
        env_config["base_url"],
        env_config["api_url"] or "-",
    )
    yield
    log.info("=== Suite finished | env=%s ===", env_config["name"])


@pytest.fixture(autouse=True)
def before_each(request):
    log.info(">>> %s", request.node.nodeid)
    yield
    report = getattr(request.node, "report_call", None)
    outcome = report.outcome.upper() if report else "NO-RUN"
    log.info("<<< %s — %s", request.node.name, outcome)


# --------------------------------------------------------------------------
# Failure handling: screenshot + Linear bug (deduplicated)
# --------------------------------------------------------------------------

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"report_{report.when}", report)
    if report.when == "call" and report.failed:
        _attach_failure_screenshot(item)
        _report_to_linear(item, report)


def _attach_failure_screenshot(item):
    page = item.funcargs.get("page")
    if page is None:
        return
    try:
        png = page.screenshot(full_page=True)
    except Exception as exc:
        log.warning("Could not capture failure screenshot: %s", exc)
        return
    SCREENSHOT_DIR.mkdir(exist_ok=True)
    path = SCREENSHOT_DIR / (re.sub(r"[^\w.-]+", "_", item.nodeid) + ".png")
    path.write_bytes(png)
    allure.attach(png, name="screenshot-on-failure",
                  attachment_type=allure.attachment_type.PNG)
    log.info("Failure screenshot saved to %s", path)


def _report_to_linear(item, report):
    if not linear_reporter.enabled():
        return
    run_url = None
    if os.environ.get("GITHUB_RUN_ID"):
        run_url = (
            f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/"
            f"{os.environ['GITHUB_REPOSITORY']}/actions/runs/"
            f"{os.environ['GITHUB_RUN_ID']}"
        )
    try:
        issue = linear_reporter.report_failure(
            item.nodeid, str(report.longrepr), run_url
        )
    except Exception as exc:  # Reporting must never break the test run.
        log.warning("Linear bug reporting failed: %s", exc)
        return
    if issue:
        allure.attach(
            f"{issue['identifier']}: {issue['url']}",
            name="linear-bug",
            attachment_type=allure.attachment_type.URI_LIST,
        )
