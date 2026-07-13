"""Site-wide internal link integrity.

Collects every same-site link from every registered page, dedupes the
destinations, and requests each one through the browser context. Any
4xx/5xx is reported together with every page that links to it.

External links are deliberately out of scope: third-party sites rate-
limit and bot-block unpredictably, which makes them a flake source, not
a signal. Cover specific critical external links (e.g. the app login)
with their own dedicated tests if needed.
"""

import json
from collections import defaultdict
from pathlib import Path

import allure
import pytest

from pages.site_page import SitePage
from utilities.logger import get_logger

log = get_logger("links")

PAGES = json.loads((Path(__file__).parents[2] / "data" / "pages.json").read_text())


@pytest.mark.ui
@allure.feature("Site pages")
@allure.story("Site connectivity")
@allure.title("No internal link on any page is broken")
@allure.severity(allure.severity_level.CRITICAL)
def test_no_broken_internal_links(page, base_url):
    linked_from = defaultdict(set)
    for entry in PAGES:
        site = SitePage(page, entry["path"], entry["name"]).open()
        for path in site.internal_link_paths():
            linked_from[path].add(entry["path"])
    log.info(
        "Collected %d unique internal destinations from %d pages",
        len(linked_from), len(PAGES),
    )

    broken = {}
    for path in sorted(linked_from):
        response = page.request.get(f"{base_url}{path}", max_redirects=5)
        if response.status >= 400:
            broken[path] = response.status
            log.info("BROKEN %s -> HTTP %d", path, response.status)

    if broken:
        allure.attach(
            json.dumps(
                {
                    path: {
                        "status": status,
                        "linked_from": sorted(linked_from[path]),
                    }
                    for path, status in broken.items()
                },
                indent=2,
            ),
            name="broken-links",
            attachment_type=allure.attachment_type.JSON,
        )
    assert not broken, (
        f"{len(broken)} broken internal link(s):\n"
        + "\n".join(
            f"- {path} → HTTP {status} (linked from "
            f"{', '.join(sorted(linked_from[path]))})"
            for path, status in broken.items()
        )
    )
