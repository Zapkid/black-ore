"""Accessibility (WCAG 2.1 A/AA) scans for every registered site page.

Each page in data/pages.json is scanned with axe-core. Serious and
critical violations fail the test; moderate/minor findings are logged
and attached to the Allure report as advisories so the signal stays
actionable without turning the suite red for cosmetic issues.
"""

import json
from pathlib import Path

import allure
import pytest
from axe_playwright_python.sync_playwright import Axe

from pages.site_page import SitePage
from utilities.logger import get_logger

log = get_logger("a11y")

PAGES = json.loads((Path(__file__).parents[2] / "data" / "pages.json").read_text())
IDS = [p["name"] for p in PAGES]

AXE = Axe()
WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]
BLOCKING_IMPACTS = {"critical", "serious"}


@pytest.mark.a11y
@allure.feature("Accessibility")
@allure.story("WCAG 2.1 A/AA")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.parametrize("entry", PAGES, ids=IDS)
def test_page_has_no_blocking_wcag_violations(page, entry):
    allure.dynamic.title(
        f"{entry['name']}: no critical/serious WCAG 2.1 A/AA violations"
    )
    SitePage(page, entry["path"], entry["name"]).open()

    results = AXE.run(
        page,
        options={
            "runOnly": {"type": "tag", "values": WCAG_TAGS},
            "resultTypes": ["violations"],
        },
    )
    violations = results.response["violations"]

    if violations:
        allure.attach(
            json.dumps(violations, indent=2),
            name="axe-violations",
            attachment_type=allure.attachment_type.JSON,
        )
        log.info(
            "%s: %d WCAG finding(s): %s",
            entry["path"],
            len(violations),
            ", ".join(f"{v['id']}[{v['impact']}]" for v in violations),
        )
    else:
        log.info("%s: no WCAG violations", entry["path"])

    blocking = [v for v in violations if v.get("impact") in BLOCKING_IMPACTS]
    assert not blocking, (
        f"{entry['path']}: {len(blocking)} blocking accessibility "
        f"violation(s):\n"
        + "\n".join(
            f"- {v['id']} ({v['impact']}): {v['help']} — "
            f"{len(v['nodes'])} element(s)"
            for v in blocking
        )
        + "\nFull details in the attached axe-violations report."
    )
