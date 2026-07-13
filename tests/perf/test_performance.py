"""Performance budgets for every registered site page.

Budgets live in data/performance_budgets.json (a ``default`` block plus
optional per-page ``overrides``) so tuning a threshold is a data change,
not a code change. Metrics come from the browser's own Performance API:

- load time      — navigation ``loadEventEnd``
- LCP            — Largest Contentful Paint (buffered observer)
- page weight    — transferSize of the document plus all subresources
- request count  — document plus all subresource fetches

Measured metrics are attached to every test's Allure report, pass or
fail, so trends are visible before a budget is breached.
"""

import json
from pathlib import Path

import allure
import pytest

from pages.site_page import SitePage
from utilities.logger import get_logger

log = get_logger("perf")

DATA_DIR = Path(__file__).parents[2] / "data"
PAGES = json.loads((DATA_DIR / "pages.json").read_text())
BUDGETS = json.loads((DATA_DIR / "performance_budgets.json").read_text())
IDS = [p["name"] for p in PAGES]

METRICS_JS = """
() => new Promise(resolve => {
    const nav = performance.getEntriesByType('navigation')[0];
    const resources = performance.getEntriesByType('resource');
    let lcp = 0;
    const observer = new PerformanceObserver(list => {
        for (const entry of list.getEntries()) {
            lcp = Math.max(lcp, entry.startTime);
        }
    });
    try {
        observer.observe({type: 'largest-contentful-paint', buffered: true});
    } catch (e) { /* LCP unsupported: leave 0 and skip that budget */ }
    setTimeout(() => {
        observer.disconnect();
        resolve({
            load_ms: nav ? nav.loadEventEnd : 0,
            lcp_ms: lcp,
            transfer_kb: Math.round(
                ((nav ? nav.transferSize : 0)
                 + resources.reduce((sum, r) => sum + (r.transferSize || 0), 0)
                ) / 1024),
            requests: 1 + resources.length,
        });
    }, 200);
})
"""


def budget_for(name: str) -> dict:
    return {**BUDGETS["default"], **BUDGETS.get("overrides", {}).get(name, {})}


@pytest.mark.perf
@allure.feature("Performance")
@allure.story("Page load budgets")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.parametrize("entry", PAGES, ids=IDS)
def test_page_meets_performance_budget(page, entry):
    allure.dynamic.title(f"{entry['name']}: within performance budget")
    SitePage(page, entry["path"], entry["name"]).open()

    metrics = page.evaluate(METRICS_JS)
    budget = budget_for(entry["name"])
    allure.attach(
        json.dumps({"measured": metrics, "budget": budget}, indent=2),
        name="performance-metrics",
        attachment_type=allure.attachment_type.JSON,
    )
    log.info(
        "%s: load=%.0fms lcp=%.0fms weight=%dKB requests=%d",
        entry["path"], metrics["load_ms"], metrics["lcp_ms"],
        metrics["transfer_kb"], metrics["requests"],
    )

    breaches = []
    if metrics["load_ms"] > budget["max_load_ms"]:
        breaches.append(
            f"load {metrics['load_ms']:.0f}ms > {budget['max_load_ms']}ms"
        )
    # LCP of 0 means the observer produced no entry (unsupported or no
    # qualifying paint) — nothing to judge, so only assert positive values.
    if 0 < budget["max_lcp_ms"] < metrics["lcp_ms"]:
        breaches.append(f"LCP {metrics['lcp_ms']:.0f}ms > {budget['max_lcp_ms']}ms")
    if metrics["transfer_kb"] > budget["max_transfer_kb"]:
        breaches.append(
            f"page weight {metrics['transfer_kb']}KB > {budget['max_transfer_kb']}KB"
        )
    if metrics["requests"] > budget["max_requests"]:
        breaches.append(
            f"{metrics['requests']} requests > {budget['max_requests']}"
        )

    assert not breaches, (
        f"{entry['path']} blows its performance budget: " + "; ".join(breaches)
    )
