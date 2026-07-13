"""Base class for page objects. New pages subclass this and set PATH."""

import re

from playwright.sync_api import Page
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from utilities.logger import get_logger


class BasePage:
    PATH = "/"

    def __init__(self, page: Page):
        self.page = page
        self.response = None
        self.log = get_logger(type(self).__name__)

    def open(self):
        self.log.info("Opening %s", self.PATH)
        self.response = self.page.goto(self.PATH, wait_until="domcontentloaded")
        try:
            # Long-polling analytics on marketing pages can keep the network
            # busy forever; a bounded wait is enough for content to settle.
            self.page.wait_for_load_state("networkidle", timeout=10_000)
        except PlaywrightTimeoutError:
            self.log.info("Network still busy after 10s on %s; continuing", self.PATH)
        self._dismiss_cookie_banner()
        return self

    def _dismiss_cookie_banner(self) -> None:
        consent = self.page.get_by_role(
            "button", name=re.compile(r"^(accept|agree|allow|got it|ok)\b", re.I)
        ).first
        try:
            consent.click(timeout=2_000)
        except Exception:
            pass  # No banner — nothing to do.
