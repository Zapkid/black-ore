"""Shared pytest configuration for the Black Ore ROI calculator suite.

Targets https://blackore.ai/pricing by default (see ``base_url`` in
pytest.ini). Two escape hatches exist for restricted environments:

* ``--mock`` serves ``mock/pricing.html`` from a local HTTP server and
  points the suite at it. Useful for verifying the suite itself when the
  real site is unreachable (CI sandboxes, offline work).
* ``PLAYWRIGHT_CHROMIUM_EXECUTABLE`` points Playwright at a pre-installed
  Chromium binary instead of the browsers ``playwright install`` manages.
"""

import http.server
import os
import threading
from pathlib import Path

import pytest

MOCK_DIR = Path(__file__).parent / "mock"


def pytest_addoption(parser):
    parser.addoption(
        "--mock",
        action="store_true",
        default=False,
        help="Run against the bundled mock pricing page instead of blackore.ai",
    )


class _MockPricingHandler(http.server.SimpleHTTPRequestHandler):
    """Serves mock/pricing.html for both / and /pricing."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(MOCK_DIR), **kwargs)

    def translate_path(self, path):
        if path.split("?")[0].rstrip("/") in ("", "/pricing"):
            return str(MOCK_DIR / "pricing.html")
        return super().translate_path(path)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def base_url(pytestconfig):
    if not pytestconfig.getoption("--mock"):
        # Fall back to --base-url / the pytest.ini default.
        return pytestconfig.getoption("base_url") or pytestconfig.getini("base_url")

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _MockPricingHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    thread.join()


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    executable = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
    if executable:
        browser_type_launch_args = {
            **browser_type_launch_args,
            "executable_path": executable,
        }
    return browser_type_launch_args
