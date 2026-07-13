"""Base class for page objects. New pages subclass this and set PATH."""

import re

from playwright.sync_api import Page

from utilities.logger import get_logger


class BasePage:
    PATH = "/"

    def __init__(self, page: Page):
        self.page = page
        self.log = get_logger(type(self).__name__)

    def open(self):
        self.log.info("Opening %s", self.PATH)
        self.page.goto(self.PATH, wait_until="domcontentloaded")
        self.page.wait_for_load_state("networkidle")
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
