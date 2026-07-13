"""Smoke tests for every public page on blackore.ai.

Pages are registered in data/pages.json (see data/README.md) — one entry
per page with its path and expectations. Every registered page gets the
full smoke battery below, and the mock environment renders each
registered page automatically, so adding a page to the registry is all
it takes to cover it.
"""

import json
import re
from pathlib import Path

import allure
import pytest

from pages.site_page import SitePage

PAGES = json.loads((Path(__file__).parents[2] / "data" / "pages.json").read_text())
IDS = [p["name"] for p in PAGES]
FORM_PAGES = [p for p in PAGES if p.get("expect_form")]

# Text that should never appear on a published marketing page.
PLACEHOLDER_RE = re.compile(r"lorem ipsum|\bNaN\b|\bundefined\b", re.I)


@pytest.fixture
def open_page(page):
    def _open(entry: dict) -> SitePage:
        return SitePage(page, entry["path"], entry["name"]).open()

    return _open


@pytest.mark.ui
@allure.feature("Site pages")
@allure.story("Per-page smoke")
class TestSitePages:
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.parametrize("entry", PAGES, ids=IDS)
    def test_page_loads_with_expected_title_and_heading(self, open_page, entry):
        allure.dynamic.title(f"{entry['name']}: loads with expected title and heading")
        site = open_page(entry)

        assert site.response is not None and site.response.ok, (
            f"{entry['path']} returned HTTP "
            f"{site.response.status if site.response else 'no response'}"
        )
        title = site.title()
        assert re.search(entry["title_pattern"], title, re.I), (
            f"{entry['path']}: title {title!r} does not match "
            f"/{entry['title_pattern']}/i"
        )
        heading = site.main_heading_matching(entry["heading_pattern"])
        assert heading.count() > 0 and heading.first.is_visible(), (
            f"{entry['path']}: no visible h1/h2 matching "
            f"/{entry['heading_pattern']}/i"
        )

    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.parametrize("entry", PAGES, ids=IDS)
    def test_page_shares_site_layout(self, open_page, entry):
        allure.dynamic.title(f"{entry['name']}: has navigation, footer and links")
        site = open_page(entry)

        assert site.navigation().count() > 0, f"{entry['path']}: no header/nav"
        assert site.footer().count() > 0, f"{entry['path']}: no footer"
        links = site.internal_link_paths()
        assert len(links) >= entry["min_internal_links"], (
            f"{entry['path']}: only {len(links)} internal links, expected at "
            f"least {entry['min_internal_links']} — page may be orphaned or broken"
        )

    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.parametrize("entry", PAGES, ids=IDS)
    def test_page_content_is_clean_and_on_topic(self, open_page, entry):
        allure.dynamic.title(f"{entry['name']}: content is on-topic with no placeholders")
        site = open_page(entry)
        text = site.body_text()

        missing = [k for k in entry["content_keywords"] if k.lower() not in text.lower()]
        assert not missing, f"{entry['path']}: expected keywords missing: {missing}"
        leftover = PLACEHOLDER_RE.search(text)
        assert not leftover, (
            f"{entry['path']}: placeholder/broken text on page: {leftover.group(0)!r}"
        )


@pytest.mark.ui
@allure.feature("Site pages")
@allure.story("Lead capture")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.parametrize("entry", FORM_PAGES, ids=[p["name"] for p in FORM_PAGES])
def test_page_offers_a_way_to_get_in_touch(open_page, entry):
    allure.dynamic.title(f"{entry['name']}: visitors can submit their details")
    site = open_page(entry)
    assert site.forms().count() > 0, (
        f"{entry['path']}: no form, input or scheduling widget found — "
        f"visitors have no way to request a demo"
    )


@pytest.mark.ui
@allure.feature("Site pages")
@allure.story("Site connectivity")
@allure.severity(allure.severity_level.CRITICAL)
def test_home_links_to_key_pages(open_page):
    """The home page should route visitors to most of the site."""
    home = next(p for p in PAGES if p["path"] == "/")
    site = open_page(home)

    on_home = set(site.internal_link_paths())
    known = {p["path"] for p in PAGES if p["path"] != "/"}
    reachable = sorted(known & on_home)
    assert len(reachable) >= len(known) // 2, (
        f"Home page links to only {len(reachable)}/{len(known)} known pages "
        f"({reachable}); navigation may be broken"
    )
