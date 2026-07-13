"""Data-driven ROI calculator tests.

Cases live in data/roi_cases.json — see data/README.md for how to add or
modify them without touching this file.
"""

import json
from pathlib import Path

import allure
import pytest

CASES = json.loads(
    (Path(__file__).parents[2] / "data" / "roi_cases.json").read_text()
)


@pytest.mark.ui
@allure.feature("Pricing page")
@allure.story("ROI calculator — data-driven estimates")
@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_roi_estimate_cases(roi_flow, env_config, case):
    allure.dynamic.title(f"ROI estimate: {case['description']}")
    outputs = roi_flow.estimate(case["inputs"])

    assert outputs, f"No results rendered for case {case['name']!r}"
    estimate = max(outputs)
    assert case["min_savings"] <= estimate <= case["max_savings"], (
        f"Case {case['name']!r}: estimate {estimate:,.0f} is outside the "
        f"sanity window [{case['min_savings']:,} … {case['max_savings']:,}]"
    )

    if env_config["name"] == "mock" and "expected_savings_mock" in case:
        assert estimate == pytest.approx(case["expected_savings_mock"], rel=0.01), (
            f"Case {case['name']!r}: mock formula expected "
            f"{case['expected_savings_mock']:,}, got {estimate:,.0f}"
        )
