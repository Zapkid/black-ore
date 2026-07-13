"""Generic page object for any marketing/content page on blackore.ai.

Driven by the page registry in data/pages.json — one instance per
registered page. Pages that grow real interactions (like the pricing
page's ROI calculator) graduate to their own page-object class.
"""

import re

from playwright.sync_api import Locator, Page

from pages.base_page import BasePage


class SitePage(BasePage):
    def __init__(self, page: Page, path: str, name: str = ""):
        super().__init__(page)
        self.PATH = path
        self.name = name or path

    def title(self) -> str:
        return self.page.title()

    def headings(self) -> Locator:
        return self.page.locator("h1, h2")

    def main_heading_matching(self, pattern: str) -> Locator:
        return self.headings().filter(has_text=re.compile(pattern, re.I))

    def navigation(self) -> Locator:
        return self.page.locator("header, nav, [role='navigation']")

    def footer(self) -> Locator:
        return self.page.locator("footer, [role='contentinfo']")

    def body_text(self) -> str:
        return self.page.locator("body").inner_text()

    def internal_link_paths(self) -> list[str]:
        """Same-site destinations of every meaningful link on the page."""
        hrefs = self.page.eval_on_selector_all(
            "a[href]", "els => els.map(el => el.getAttribute('href'))"
        )
        paths = []
        for href in hrefs:
            href = (href or "").strip()
            if href.startswith("/") and href != "/#":
                paths.append(href.split("#")[0].split("?")[0] or "/")
            elif re.match(r"https?://(www\.)?blackore\.ai", href):
                paths.append(re.sub(r"https?://[^/]+", "", href) or "/")
        return paths

    def forms(self) -> Locator:
        """Anything a visitor could submit: forms, standalone inputs, or an
        embedded scheduler widget."""
        return self.page.locator(
            "form, input:not([type='hidden']), textarea, "
            "iframe[src*='calendly'], iframe[src*='hsforms'], "
            "iframe[src*='hubspot'], iframe[src*='typeform']"
        )
